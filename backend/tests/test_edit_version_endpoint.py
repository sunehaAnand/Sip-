from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat


async def _audit_entries_for(db_session, entity_id) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Edit Version Endpoint Test Source {uuid4()}",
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
        external_id=f"edit-version-endpoint-item-{uuid4()}",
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
async def test_upload_advance_download_round_trip(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("editor-1", {"editor"})

    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions",
        files={"file": ("raw.mp4", b"raw footage bytes", "video/mp4")},
    )
    assert create_resp.status_code == 201
    v1 = create_resp.json()
    assert v1["level"] == "raw"

    advance_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions/advance",
        data={"level": "rough", "diff_metadata": '{"notes": "first assembly cut"}'},
        files={"file": ("rough.mp4", b"rough cut bytes", "video/mp4")},
    )
    assert advance_resp.status_code == 200
    v2 = advance_resp.json()
    assert v2["level"] == "rough"
    assert v2["diff_metadata"] == {"notes": "first assembly cut"}

    download_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/edit-versions/{v2['id']}/download"
    )
    assert download_resp.status_code == 200
    assert download_resp.content == b"rough cut bytes"
    assert "rough.mp4" in download_resp.headers["content-disposition"]

    history_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/edit-versions")
    assert [v["level"] for v in history_resp.json()] == ["raw", "rough"]

    audit_entries = await _audit_entries_for(db_session, v1["id"])
    assert audit_entries[0].action == "edit_version.created"
    advance_audit = await _audit_entries_for(db_session, v2["id"])
    assert advance_audit[0].action == "edit_version.level_advanced"


@pytest.mark.asyncio
async def test_skipping_a_level_returns_409(async_client, db_session, set_current_user) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("editor-1", {"editor"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions",
        files={"file": ("raw.mp4", b"raw", "video/mp4")},
    )

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions/advance",
        data={"level": "fine"},
        files={"file": ("skip.mp4", b"skip", "video/mp4")},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_malformed_diff_metadata_returns_422(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("editor-1", {"editor"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions",
        files={"file": ("raw.mp4", b"raw", "video/mp4")},
    )

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions/advance",
        data={"level": "rough", "diff_metadata": "{not valid json"},
        files={"file": ("rough.mp4", b"rough", "video/mp4")},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_editor_cannot_sign_off_executive_producer_can(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("editor-1", {"editor"})
    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions",
        files={"file": ("raw.mp4", b"raw", "video/mp4")},
    )
    version_id = create_resp.json()["id"]

    editor_attempt = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions/{version_id}/sign-off"
    )
    assert editor_attempt.status_code == 403

    set_current_user("exec-1", {"executive_producer"})
    sign_off_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/edit-versions/{version_id}/sign-off"
    )
    assert sign_off_resp.status_code == 200
    assert sign_off_resp.json()["signed_off_by"] == "exec-1"

    audit_entries = await _audit_entries_for(db_session, version_id)
    assert audit_entries[-1].action == "edit_version.signed_off"
    assert audit_entries[-1].actor_sub == "exec-1"
