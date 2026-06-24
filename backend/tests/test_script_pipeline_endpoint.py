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
        name=f"Script Endpoint Test Source {uuid4()}",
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
        external_id=f"script-endpoint-item-{uuid4()}",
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
async def test_production_manager_can_create_and_advance_script(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})

    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts", json={"content": "outline draft"}
    )
    assert create_resp.status_code == 201
    script_v1 = create_resp.json()
    assert script_v1["stage"] == "outline"

    advance_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts/advance",
        json={"content": "draft1 content", "stage": "draft1"},
    )
    assert advance_resp.status_code == 200
    script_v2 = advance_resp.json()
    assert script_v2["stage"] == "draft1"
    assert script_v2["version"] == 2
    assert "draft1 content" in script_v2["diff"]

    latest_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/scripts/latest")
    assert latest_resp.json()["id"] == script_v2["id"]

    history_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/scripts")
    assert [s["stage"] for s in history_resp.json()] == ["outline", "draft1"]

    audit_entries = await _audit_entries_for(db_session, script_v1["id"])
    assert audit_entries[0].action == "script.created"

    advance_audit = await _audit_entries_for(db_session, script_v2["id"])
    assert advance_audit[0].action == "script.stage_advanced"


@pytest.mark.asyncio
async def test_anchor_can_read_but_not_write(async_client, db_session, set_current_user) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts", json={"content": "outline draft"}
    )

    set_current_user("anchor-1", {"anchor"})
    read_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/scripts/latest")
    assert read_resp.status_code == 200

    write_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts/advance",
        json={"content": "anchor trying to edit", "stage": "draft1"},
    )
    assert write_resp.status_code == 403


@pytest.mark.asyncio
async def test_skipping_a_stage_returns_409(async_client, db_session, set_current_user) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts", json={"content": "outline draft"}
    )

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts/advance",
        json={"content": "skip ahead", "stage": "draft2"},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_locked_script_rejects_further_advance_via_api(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts", json={"content": "v1"}
    )

    for stage in ["draft1", "draft2", "review", "approval", "final", "locked"]:
        resp = await async_client.post(
            f"/api/v1/show-briefs/{brief.id}/scripts/advance",
            json={"content": f"content at {stage}", "stage": stage},
        )
        assert resp.status_code == 200

    final_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts/advance",
        json={"content": "trying to edit locked", "stage": "locked"},
    )
    assert final_resp.status_code == 409
