from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.models.content_item import ContentItem
from app.models.edit_version import EditLevel
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.qc_checklist import QCChecklistItem
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.edit_version import (
    STAGE_ORDER,
    advance_or_revise_edit_version,
    create_initial_edit_version,
)
from app.services.qc_checklist import QC_ITEMS, create_qc_checklist, sign_off_item


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"QC Test Source {uuid4()}",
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
        external_id=f"qc-item-{uuid4()}",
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


async def _make_master_edit_version(db_session, brief: ShowBrief):
    version = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="raw.mp4",
        content_type="video/mp4",
        content=b"raw footage",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    for level in STAGE_ORDER[1:]:
        version = await advance_or_revise_edit_version(
            db_session,
            version,
            file_name=f"{level.value}.mp4",
            content_type="video/mp4",
            content=f"content at {level.value}".encode(),
            level=level,
            diff_metadata=None,
            uploaded_by="editor-1",
        )
        await db_session.commit()

    assert version.level == EditLevel.MASTER
    return version


@pytest.mark.asyncio
async def test_create_qc_checklist_starts_pending_with_nine_items(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)

    checklist = await create_qc_checklist(db_session, edit_version=version)
    await db_session.commit()

    assert checklist.status.value == "pending"
    assert checklist.qc_score == 0
    assert len(checklist.checklist) == 9
    assert all(entry["passed"] is None for entry in checklist.checklist.values())


@pytest.mark.asyncio
async def test_cannot_create_qc_for_non_master_version(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="raw.mp4",
        content_type="video/mp4",
        content=b"raw footage",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="only be run against the master"):
        await create_qc_checklist(db_session, edit_version=version)


@pytest.mark.asyncio
async def test_cannot_create_second_checklist_for_same_version(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    await create_qc_checklist(db_session, edit_version=version)
    await db_session.commit()

    with pytest.raises(ValueError, match="already has a QC checklist"):
        await create_qc_checklist(db_session, edit_version=version)


@pytest.mark.asyncio
async def test_score_tracks_passed_fraction_while_pending(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    checklist = await create_qc_checklist(db_session, edit_version=version)
    await db_session.commit()

    for item in QC_ITEMS[:3]:
        checklist = await sign_off_item(
            db_session, checklist, item, passed=True, notes=None, signed_off_by="editor-1"
        )
        await db_session.commit()

    assert checklist.status.value == "pending"
    assert checklist.qc_score == round(100 * 3 / 9)


@pytest.mark.asyncio
async def test_all_items_passing_flips_status_to_passed_with_full_score(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    checklist = await create_qc_checklist(db_session, edit_version=version)
    await db_session.commit()

    for item in QC_ITEMS:
        checklist = await sign_off_item(
            db_session, checklist, item, passed=True, notes=None, signed_off_by="editor-1"
        )
        await db_session.commit()

    assert checklist.status.value == "passed"
    assert checklist.qc_score == 100
    export_entry = checklist.checklist[QCChecklistItem.EXPORT_FORMAT_COMPLIANCE.value]
    assert export_entry["signed_off_by"] == "editor-1"


@pytest.mark.asyncio
async def test_single_failed_item_flips_status_to_failed_immediately(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    checklist = await create_qc_checklist(db_session, edit_version=version)
    await db_session.commit()

    checklist = await sign_off_item(
        db_session,
        checklist,
        QCChecklistItem.AUDIO_LEVELS,
        passed=False,
        notes="Dialogue clipping in segment 2",
        signed_off_by="editor-1",
    )
    await db_session.commit()

    assert checklist.status.value == "failed"
    # other 8 items are still unsigned — failed fires the moment any item fails
    assert checklist.checklist[QCChecklistItem.COLOR_GRADING.value]["passed"] is None


@pytest.mark.asyncio
async def test_flipping_a_failed_item_to_passed_can_recover_to_passed(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    checklist = await create_qc_checklist(db_session, edit_version=version)
    await db_session.commit()

    for item in QC_ITEMS:
        checklist = await sign_off_item(
            db_session, checklist, item, passed=True, notes=None, signed_off_by="editor-1"
        )
        await db_session.commit()
    assert checklist.status.value == "passed"

    checklist = await sign_off_item(
        db_session,
        checklist,
        QCChecklistItem.WATERMARK_PLACEMENT,
        passed=False,
        notes="Watermark missing on outro card",
        signed_off_by="editor-1",
    )
    await db_session.commit()
    assert checklist.status.value == "failed"

    checklist = await sign_off_item(
        db_session,
        checklist,
        QCChecklistItem.WATERMARK_PLACEMENT,
        passed=True,
        notes="Fixed",
        signed_off_by="editor-1",
    )
    await db_session.commit()
    assert checklist.status.value == "passed"
    assert checklist.qc_score == 100
