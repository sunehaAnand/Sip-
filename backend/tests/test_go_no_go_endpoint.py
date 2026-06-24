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
        name=f"GoNoGo Endpoint Test Source {uuid4()}",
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
        external_id=f"go-no-go-endpoint-item-{uuid4()}",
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


ALL_ITEMS = [
    "crew_confirmed",
    "equipment_ready",
    "script_locked",
    "guest_confirmed",
    "location_secured",
    "power_connectivity_verified",
    "av_equipment_tested",
    "lighting_verified",
    "legal_clearance",
    "safety_check",
]


@pytest.mark.asyncio
async def test_create_and_sign_off_each_item_writes_individual_audit_entries(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})

    create_resp = await async_client.post(f"/api/v1/show-briefs/{brief.id}/go-no-go")
    assert create_resp.status_code == 201
    check = create_resp.json()
    assert check["status"] == "pending"

    for item in ALL_ITEMS:
        resp = await async_client.post(
            f"/api/v1/show-briefs/{brief.id}/go-no-go/items/{item}/sign-off",
            json={"passed": True},
        )
        assert resp.status_code == 200

    final_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/go-no-go")
    assert final_resp.json()["status"] == "go"

    audit_entries = await _audit_entries_for(db_session, check["id"])
    actions = [e.action for e in audit_entries]
    # 1 create + 10 individual sign-offs, one audit entry per item
    assert actions == ["go_no_go.created"] + ["go_no_go.item_signed_off"] * 10
    assert all(e.actor_sub == "pm-1" for e in audit_entries)

    item_names_audited = [e.after["item"] for e in audit_entries[1:]]
    assert item_names_audited == ALL_ITEMS


@pytest.mark.asyncio
async def test_failed_item_returns_no_go_status(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief.id}/go-no-go")

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/go-no-go/items/safety_check/sign-off",
        json={"passed": False, "notes": "Fire exit blocked"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "no_go"
    assert resp.json()["checklist"]["safety_check"]["notes"] == "Fire exit blocked"


@pytest.mark.asyncio
async def test_creating_second_check_returns_409(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief.id}/go-no-go")

    resp = await async_client.post(f"/api/v1/show-briefs/{brief.id}/go-no-go")
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access(async_client, db_session, set_current_user) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.post(f"/api/v1/show-briefs/{brief.id}/go-no-go")
    assert resp.status_code == 403
