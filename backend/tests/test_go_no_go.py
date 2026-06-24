from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.models.content_item import ContentItem
from app.models.go_no_go_check import GoNoGoItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.go_no_go import GO_NO_GO_ITEMS, create_go_no_go_check, sign_off_item


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"GoNoGo Test Source {uuid4()}",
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
        external_id=f"go-no-go-item-{uuid4()}",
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

    brief = ShowBrief(
        content_item_id=item.id,
        format_id=fmt.id,
        title="Tax Reform Brief",
        topic="Tax Reform",
        angle="Middle class impact",
        why_selected="x",
        why_now="x",
        why_important="x",
        what_impact="x",
        what_awareness="x",
        audience_profile="x",
        episode_number=1,
        status=ShowBriefStatus.DRAFT,
        created_by="test-user",
    )
    db_session.add(brief)
    await db_session.commit()
    return brief


@pytest.mark.asyncio
async def test_create_go_no_go_check_starts_pending_with_ten_items(db_session) -> None:
    brief = await _make_show_brief(db_session)

    check = await create_go_no_go_check(db_session, show_brief_id=brief.id)
    await db_session.commit()

    assert check.status.value == "pending"
    assert len(check.checklist) == 10
    assert all(entry["passed"] is None for entry in check.checklist.values())


@pytest.mark.asyncio
async def test_cannot_create_second_check_for_same_brief(db_session) -> None:
    brief = await _make_show_brief(db_session)
    await create_go_no_go_check(db_session, show_brief_id=brief.id)
    await db_session.commit()

    with pytest.raises(ValueError, match="already has a go/no-go check"):
        await create_go_no_go_check(db_session, show_brief_id=brief.id)


@pytest.mark.asyncio
async def test_status_stays_pending_until_all_items_signed_off(db_session) -> None:
    brief = await _make_show_brief(db_session)
    check = await create_go_no_go_check(db_session, show_brief_id=brief.id)
    await db_session.commit()

    for item in GO_NO_GO_ITEMS[:-1]:
        check = await sign_off_item(
            db_session, check, item, passed=True, notes=None, signed_off_by="pm-1"
        )
        await db_session.commit()
        assert check.status.value == "pending"


@pytest.mark.asyncio
async def test_all_items_passing_flips_status_to_go(db_session) -> None:
    brief = await _make_show_brief(db_session)
    check = await create_go_no_go_check(db_session, show_brief_id=brief.id)
    await db_session.commit()

    for item in GO_NO_GO_ITEMS:
        check = await sign_off_item(
            db_session, check, item, passed=True, notes=None, signed_off_by="pm-1"
        )
        await db_session.commit()

    assert check.status.value == "go"
    assert check.checklist[GoNoGoItem.SAFETY_CHECK.value]["signed_off_by"] == "pm-1"


@pytest.mark.asyncio
async def test_single_failed_item_flips_status_to_no_go_immediately(db_session) -> None:
    brief = await _make_show_brief(db_session)
    check = await create_go_no_go_check(db_session, show_brief_id=brief.id)
    await db_session.commit()

    check = await sign_off_item(
        db_session,
        check,
        GoNoGoItem.EQUIPMENT_READY,
        passed=False,
        notes="Camera B still in repair",
        signed_off_by="pm-1",
    )
    await db_session.commit()

    assert check.status.value == "no_go"
    # other 9 items are still unsigned — no_go fires the moment any item fails
    assert check.checklist[GoNoGoItem.CREW_CONFIRMED.value]["passed"] is None


@pytest.mark.asyncio
async def test_flipping_a_failed_item_to_passed_can_recover_to_go(db_session) -> None:
    brief = await _make_show_brief(db_session)
    check = await create_go_no_go_check(db_session, show_brief_id=brief.id)
    await db_session.commit()

    for item in GO_NO_GO_ITEMS:
        check = await sign_off_item(
            db_session, check, item, passed=True, notes=None, signed_off_by="pm-1"
        )
        await db_session.commit()
    assert check.status.value == "go"

    check = await sign_off_item(
        db_session,
        check,
        GoNoGoItem.SAFETY_CHECK,
        passed=False,
        notes="Fire exit blocked, re-checking",
        signed_off_by="pm-1",
    )
    await db_session.commit()
    assert check.status.value == "no_go"

    check = await sign_off_item(
        db_session,
        check,
        GoNoGoItem.SAFETY_CHECK,
        passed=True,
        notes="Cleared",
        signed_off_by="pm-1",
    )
    await db_session.commit()
    assert check.status.value == "go"
