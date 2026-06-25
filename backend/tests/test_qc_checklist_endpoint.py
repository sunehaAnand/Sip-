from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.edit_version import (
    STAGE_ORDER,
    advance_or_revise_edit_version,
    create_initial_edit_version,
)


async def _audit_entries_for(db_session, entity_id) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"QC Endpoint Test Source {uuid4()}",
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
        external_id=f"qc-endpoint-item-{uuid4()}",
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

    return version


ALL_ITEMS = [
    "audio_levels",
    "color_grading",
    "caption_accuracy",
    "lower_thirds_accuracy",
    "brand_guidelines_compliance",
    "duration_compliance",
    "watermark_placement",
    "transition_smoothness",
    "export_format_compliance",
]


@pytest.mark.asyncio
async def test_create_and_sign_off_each_item_writes_individual_audit_entries(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    set_current_user("editor-1", {"editor"})

    base = f"/api/v1/show-briefs/{brief.id}/edit-versions/{version.id}/qc"
    create_resp = await async_client.post(base)
    assert create_resp.status_code == 201
    checklist = create_resp.json()
    assert checklist["status"] == "pending"
    assert checklist["qc_score"] == 0

    for item in ALL_ITEMS:
        resp = await async_client.post(f"{base}/items/{item}/sign-off", json={"passed": True})
        assert resp.status_code == 200

    final_resp = await async_client.get(base)
    assert final_resp.json()["status"] == "passed"
    assert final_resp.json()["qc_score"] == 100

    audit_entries = await _audit_entries_for(db_session, checklist["id"])
    actions = [e.action for e in audit_entries]
    # 1 create + 9 individual sign-offs, one audit entry per item
    assert actions == ["qc_checklist.created"] + ["qc_checklist.item_signed_off"] * 9
    assert all(e.actor_sub == "editor-1" for e in audit_entries)

    item_names_audited = [e.after["item"] for e in audit_entries[1:]]
    assert item_names_audited == ALL_ITEMS


@pytest.mark.asyncio
async def test_failed_item_returns_failed_status(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    set_current_user("editor-1", {"editor"})

    base = f"/api/v1/show-briefs/{brief.id}/edit-versions/{version.id}/qc"
    await async_client.post(base)

    resp = await async_client.post(
        f"{base}/items/audio_levels/sign-off",
        json={"passed": False, "notes": "Dialogue clipping in segment 2"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "failed"
    assert resp.json()["checklist"]["audio_levels"]["notes"] == "Dialogue clipping in segment 2"


@pytest.mark.asyncio
async def test_creating_second_checklist_returns_409(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    set_current_user("editor-1", {"editor"})

    base = f"/api/v1/show-briefs/{brief.id}/edit-versions/{version.id}/qc"
    await async_client.post(base)

    resp = await async_client.post(base)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_creating_checklist_for_non_master_version_returns_409(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    raw_version = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="raw.mp4",
        content_type="video/mp4",
        content=b"raw footage",
        uploaded_by="editor-1",
    )
    await db_session.commit()
    set_current_user("editor-1", {"editor"})

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions/{raw_version.id}/qc"
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access(async_client, db_session, set_current_user) -> None:
    brief = await _make_show_brief(db_session)
    version = await _make_master_edit_version(db_session, brief)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions/{version.id}/qc"
    )
    assert resp.status_code == 403
