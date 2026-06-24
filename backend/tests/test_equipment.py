from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.schemas.equipment_booking import EquipmentBookingCreate, EquipmentBookingUpdate
from app.schemas.equipment_item import EquipmentItemCreate, EquipmentItemUpdate
from app.services.equipment_booking import (
    EquipmentConflictError,
    EquipmentUnavailableError,
    create_equipment_booking,
    list_bookings_for_brief,
    update_equipment_booking,
)
from app.services.equipment_item import create_equipment_item, update_equipment_item


async def _make_show_brief(db_session, **overrides) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Equipment Test Source {uuid4()}",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id=f"equipment-item-{uuid4()}",
        body="content body",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name=f"Panel {uuid4()}",
        purpose="Multi-guest debate",
        format_type="panel_discussion",
        ideal_duration_min=20,
        ideal_duration_max=35,
        guest_count_min=3,
        guest_count_max=5,
        best_for="Controversial topics",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(fmt)
    await db_session.flush()

    data = {
        "content_item_id": item.id,
        "format_id": fmt.id,
        "title": "Tax Reform Brief",
        "topic": "Tax Reform",
        "angle": "Middle class impact",
        "why_selected": "x",
        "why_now": "x",
        "why_important": "x",
        "what_impact": "x",
        "what_awareness": "x",
        "audience_profile": "x",
        "episode_number": 1,
        "status": ShowBriefStatus.DRAFT,
        "created_by": "test-user",
    }
    data.update(overrides)
    brief = ShowBrief(**data)
    db_session.add(brief)
    await db_session.commit()
    return brief


def _item_payload(**overrides) -> EquipmentItemCreate:
    data = {
        "name": f"Camera {uuid4()}",
        "equipment_type": "camera",
        "serial_number": f"SN-{uuid4()}",
        "status": "available",
        "notes": None,
    }
    data.update(overrides)
    return EquipmentItemCreate(**data)


def _booking_payload(show_brief_id, **overrides) -> EquipmentBookingCreate:
    now = datetime.now(UTC)
    data = {
        "show_brief_id": show_brief_id,
        "call_time": now,
        "wrap_time": now + timedelta(hours=4),
        "notes": None,
    }
    data.update(overrides)
    return EquipmentBookingCreate(**data)


@pytest.mark.asyncio
async def test_create_equipment_item(db_session) -> None:
    item = await create_equipment_item(db_session, _item_payload())
    await db_session.commit()
    assert item.status.value == "available"


@pytest.mark.asyncio
async def test_book_available_item_succeeds(db_session) -> None:
    item = await create_equipment_item(db_session, _item_payload())
    brief = await _make_show_brief(db_session)
    await db_session.commit()

    booking = await create_equipment_booking(
        db_session, item, _booking_payload(brief.id), booked_by="pm-1"
    )
    await db_session.commit()
    assert booking.equipment_item_id == item.id


@pytest.mark.asyncio
async def test_cannot_book_retired_item(db_session) -> None:
    item = await create_equipment_item(db_session, _item_payload(status="retired"))
    brief = await _make_show_brief(db_session)
    await db_session.commit()

    with pytest.raises(EquipmentUnavailableError, match="retired"):
        await create_equipment_booking(
            db_session, item, _booking_payload(brief.id), booked_by="pm-1"
        )


@pytest.mark.asyncio
async def test_overlapping_booking_for_same_item_is_rejected(db_session) -> None:
    item = await create_equipment_item(db_session, _item_payload())
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    await db_session.commit()
    now = datetime.now(UTC)

    await create_equipment_booking(
        db_session,
        item,
        _booking_payload(brief_a.id, call_time=now, wrap_time=now + timedelta(hours=4)),
        booked_by="pm-1",
    )
    await db_session.commit()

    with pytest.raises(EquipmentConflictError, match="already booked"):
        await create_equipment_booking(
            db_session,
            item,
            _booking_payload(
                brief_b.id,
                call_time=now + timedelta(hours=3),
                wrap_time=now + timedelta(hours=6),
            ),
            booked_by="pm-1",
        )


@pytest.mark.asyncio
async def test_non_overlapping_booking_for_same_item_is_allowed(db_session) -> None:
    item = await create_equipment_item(db_session, _item_payload())
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    await db_session.commit()
    now = datetime.now(UTC)

    await create_equipment_booking(
        db_session,
        item,
        _booking_payload(brief_a.id, call_time=now, wrap_time=now + timedelta(hours=4)),
        booked_by="pm-1",
    )
    await db_session.commit()

    second = await create_equipment_booking(
        db_session,
        item,
        _booking_payload(
            brief_b.id, call_time=now + timedelta(hours=5), wrap_time=now + timedelta(hours=8)
        ),
        booked_by="pm-1",
    )
    await db_session.commit()
    assert second.equipment_item_id == item.id


@pytest.mark.asyncio
async def test_different_items_can_overlap(db_session) -> None:
    item_a = await create_equipment_item(db_session, _item_payload())
    item_b = await create_equipment_item(db_session, _item_payload())
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    await db_session.commit()
    now = datetime.now(UTC)

    await create_equipment_booking(
        db_session,
        item_a,
        _booking_payload(brief_a.id, call_time=now, wrap_time=now + timedelta(hours=4)),
        booked_by="pm-1",
    )
    await db_session.commit()

    second = await create_equipment_booking(
        db_session,
        item_b,
        _booking_payload(brief_b.id, call_time=now, wrap_time=now + timedelta(hours=4)),
        booked_by="pm-1",
    )
    await db_session.commit()
    assert second.equipment_item_id == item_b.id


@pytest.mark.asyncio
async def test_update_into_a_conflicting_window_is_rejected(db_session) -> None:
    item = await create_equipment_item(db_session, _item_payload())
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    await db_session.commit()
    now = datetime.now(UTC)

    await create_equipment_booking(
        db_session,
        item,
        _booking_payload(brief_a.id, call_time=now, wrap_time=now + timedelta(hours=4)),
        booked_by="pm-1",
    )
    await db_session.commit()

    second = await create_equipment_booking(
        db_session,
        item,
        _booking_payload(
            brief_b.id, call_time=now + timedelta(hours=10), wrap_time=now + timedelta(hours=14)
        ),
        booked_by="pm-1",
    )
    await db_session.commit()

    with pytest.raises(EquipmentConflictError, match="already booked"):
        await update_equipment_booking(
            db_session,
            second,
            EquipmentBookingUpdate(
                call_time=now + timedelta(hours=3), wrap_time=now + timedelta(hours=7)
            ),
        )


@pytest.mark.asyncio
async def test_list_bookings_for_brief_spans_multiple_items(db_session) -> None:
    item_a = await create_equipment_item(db_session, _item_payload())
    item_b = await create_equipment_item(db_session, _item_payload())
    brief = await _make_show_brief(db_session)
    await db_session.commit()
    now = datetime.now(UTC)

    await create_equipment_booking(
        db_session, item_a, _booking_payload(brief.id), booked_by="pm-1"
    )
    await create_equipment_booking(
        db_session,
        item_b,
        _booking_payload(brief.id, call_time=now, wrap_time=now + timedelta(hours=2)),
        booked_by="pm-1",
    )
    await db_session.commit()

    bookings = await list_bookings_for_brief(db_session, brief.id)
    assert len(bookings) == 2


@pytest.mark.asyncio
async def test_setting_item_to_in_repair_does_not_affect_existing_bookings(db_session) -> None:
    item = await create_equipment_item(db_session, _item_payload())
    brief = await _make_show_brief(db_session)
    await db_session.commit()

    booking = await create_equipment_booking(
        db_session, item, _booking_payload(brief.id), booked_by="pm-1"
    )
    await db_session.commit()

    updated_item = await update_equipment_item(
        db_session, item, EquipmentItemUpdate(status="in_repair")
    )
    await db_session.commit()

    assert updated_item.status.value == "in_repair"
    assert booking.equipment_item_id == updated_item.id  # existing booking untouched
