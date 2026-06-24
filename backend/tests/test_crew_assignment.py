from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.schemas.crew_assignment import CrewAssignmentCreate, CrewAssignmentUpdate
from app.services.call_sheet import generate_call_sheet_pdf
from app.services.crew_assignment import (
    CrewConflictError,
    create_crew_assignment,
    list_crew_assignments,
    update_crew_assignment,
)


async def _make_show_brief(db_session, **overrides) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Crew Test Source {uuid4()}",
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
        external_id=f"crew-item-{uuid4()}",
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


def _unique_name() -> str:
    # No test-scoping field on this table, and crew_member_name is the
    # conflict-detection key — every test needs its own name, or leftover
    # bookings from earlier runs cause false conflicts.
    return f"Crew Member {uuid4()}"


def _payload(**overrides) -> CrewAssignmentCreate:
    now = datetime.now(UTC)
    data = {
        "crew_member_name": _unique_name(),
        "crew_member_contact": "crew@example.com",
        "role": "camera_operator",
        "call_time": now,
        "wrap_time": now + timedelta(hours=4),
        "location": "Studio 2",
        "notes": None,
        "confirmed": False,
    }
    data.update(overrides)
    return CrewAssignmentCreate(**data)


@pytest.mark.asyncio
async def test_create_crew_assignment(db_session) -> None:
    brief = await _make_show_brief(db_session)
    name = _unique_name()

    assignment = await create_crew_assignment(
        db_session,
        show_brief_id=brief.id,
        payload=_payload(crew_member_name=name),
        created_by="pm-1",
    )
    await db_session.commit()

    assert assignment.crew_member_name == name
    assert assignment.confirmed is False


@pytest.mark.asyncio
async def test_overlapping_booking_for_same_crew_member_is_rejected(db_session) -> None:
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    name = _unique_name()
    now = datetime.now(UTC)

    await create_crew_assignment(
        db_session,
        show_brief_id=brief_a.id,
        payload=_payload(crew_member_name=name, call_time=now, wrap_time=now + timedelta(hours=4)),
        created_by="pm-1",
    )
    await db_session.commit()

    with pytest.raises(CrewConflictError, match="already booked"):
        await create_crew_assignment(
            db_session,
            show_brief_id=brief_b.id,
            # overlaps the first booking's window by 1 hour
            payload=_payload(
                crew_member_name=name,
                call_time=now + timedelta(hours=3),
                wrap_time=now + timedelta(hours=6),
            ),
            created_by="pm-1",
        )


@pytest.mark.asyncio
async def test_non_overlapping_booking_for_same_crew_member_is_allowed(db_session) -> None:
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    name = _unique_name()
    now = datetime.now(UTC)

    await create_crew_assignment(
        db_session,
        show_brief_id=brief_a.id,
        payload=_payload(crew_member_name=name, call_time=now, wrap_time=now + timedelta(hours=4)),
        created_by="pm-1",
    )
    await db_session.commit()

    second = await create_crew_assignment(
        db_session,
        show_brief_id=brief_b.id,
        payload=_payload(
            crew_member_name=name,
            call_time=now + timedelta(hours=5),
            wrap_time=now + timedelta(hours=8),
        ),
        created_by="pm-1",
    )
    await db_session.commit()
    assert second.crew_member_name == name


@pytest.mark.asyncio
async def test_different_crew_members_can_overlap(db_session) -> None:
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    now = datetime.now(UTC)

    await create_crew_assignment(
        db_session,
        show_brief_id=brief_a.id,
        payload=_payload(call_time=now, wrap_time=now + timedelta(hours=4)),
        created_by="pm-1",
    )
    await db_session.commit()

    name_b = _unique_name()
    second = await create_crew_assignment(
        db_session,
        show_brief_id=brief_b.id,
        payload=_payload(
            crew_member_name=name_b,
            crew_member_contact="other@example.com",
            call_time=now,
            wrap_time=now + timedelta(hours=4),
        ),
        created_by="pm-1",
    )
    await db_session.commit()
    assert second.crew_member_name == name_b


@pytest.mark.asyncio
async def test_update_into_a_conflicting_window_is_rejected(db_session) -> None:
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    name_a = _unique_name()
    name_b = _unique_name()
    now = datetime.now(UTC)

    await create_crew_assignment(
        db_session,
        show_brief_id=brief_a.id,
        payload=_payload(
            crew_member_name=name_a, call_time=now, wrap_time=now + timedelta(hours=4)
        ),
        created_by="pm-1",
    )
    await db_session.commit()

    # overlaps name_a's [now, now+4] window by 1 hour, so renaming this
    # assignment to name_a below should trigger the conflict check.
    second = await create_crew_assignment(
        db_session,
        show_brief_id=brief_b.id,
        payload=_payload(
            crew_member_name=name_b,
            crew_member_contact="other@example.com",
            call_time=now + timedelta(hours=3),
            wrap_time=now + timedelta(hours=7),
        ),
        created_by="pm-1",
    )
    await db_session.commit()

    with pytest.raises(CrewConflictError, match="already booked"):
        await update_crew_assignment(
            db_session,
            second,
            CrewAssignmentUpdate(crew_member_name=name_a, crew_member_contact="other@example.com"),
        )


@pytest.mark.asyncio
async def test_updating_unrelated_field_does_not_trigger_conflict_check(db_session) -> None:
    brief = await _make_show_brief(db_session)
    assignment = await create_crew_assignment(
        db_session, show_brief_id=brief.id, payload=_payload(), created_by="pm-1"
    )
    await db_session.commit()

    updated = await update_crew_assignment(
        db_session, assignment, CrewAssignmentUpdate(confirmed=True)
    )
    await db_session.commit()
    assert updated.confirmed is True


@pytest.mark.asyncio
async def test_call_sheet_pdf_is_well_formed(db_session) -> None:
    brief = await _make_show_brief(db_session)
    await create_crew_assignment(
        db_session, show_brief_id=brief.id, payload=_payload(), created_by="pm-1"
    )
    await db_session.commit()

    assignments = await list_crew_assignments(db_session, brief.id)
    pdf_bytes = generate_call_sheet_pdf(brief, assignments)

    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 500


@pytest.mark.asyncio
async def test_call_sheet_pdf_with_no_crew_still_generates(db_session) -> None:
    brief = await _make_show_brief(db_session)
    pdf_bytes = generate_call_sheet_pdf(brief, [])
    assert pdf_bytes.startswith(b"%PDF")
