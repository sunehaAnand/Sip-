from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat


async def _audit_entries_for(db_session, entity_id: UUID | str) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _seed_pipeline_inputs(db_session) -> tuple[ContentItem, ShowFormat]:
    source = IntelligenceSource(
        name=f"Broadcast Approval Test Source {uuid4()}",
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
        external_id=f"broadcast-approval-item-{uuid4()}",
        body="content body",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name=f"Panel Discussion {uuid4()}",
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
    await db_session.commit()
    return item, fmt


async def _create_and_fully_approve_brief(async_client, set_current_user, db_session) -> str:
    """Broadcast approval (M10) shouldn't start before a show clears M06 —
    same precondition POL-SIP-039/047 already exercise for M07/M08/M09.
    """
    item, fmt = await _seed_pipeline_inputs(db_session)

    set_current_user("content-lead-1", {"content_lead"})
    create_resp = await async_client.post(
        "/api/v1/show-briefs",
        json={
            "content_item_id": str(item.id),
            "format_id": str(fmt.id),
            "title": "Tax Reform: What It Means For You",
            "topic": "Tax Reform",
            "angle": "How the new tax slabs hit the middle class",
            "why_selected": "High public interest and direct financial impact",
            "why_now": "Reform was announced this week",
            "why_important": "Affects every taxpayer",
            "what_impact": "Viewers understand their new tax liability",
            "what_awareness": "Raises awareness of new compliance deadlines",
            "audience_profile": "Working professionals, 25-45",
            "episode_number": 24,
        },
    )
    assert create_resp.status_code == 201
    brief_id = create_resp.json()["id"]

    await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/approvals/content/approve", json={})

    set_current_user("exec-1", {"executive_producer"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/approvals/editorial/approve", json={})
    await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/management/approve", json={}
    )

    brief_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert brief_resp.json()["status"] == "approved"
    return brief_id


@pytest.mark.asyncio
async def test_start_creates_three_pending_gates_in_order(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)

    set_current_user("pm-1", {"production_manager"})
    resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")
    assert resp.status_code == 201
    gates = resp.json()
    assert [g["gate"] for g in gates] == ["legal", "editorial", "management"]
    assert all(g["status"] == "pending" for g in gates)


@pytest.mark.asyncio
async def test_cannot_start_before_show_brief_approved(
    async_client, db_session, set_current_user
) -> None:
    item, fmt = await _seed_pipeline_inputs(db_session)
    set_current_user("content-lead-1", {"content_lead"})
    create_resp = await async_client.post(
        "/api/v1/show-briefs",
        json={
            "content_item_id": str(item.id),
            "format_id": str(fmt.id),
            "title": "Draft Show",
            "topic": "Tax Reform",
            "angle": "x",
            "why_selected": "x",
            "why_now": "x",
            "why_important": "x",
            "what_impact": "x",
            "what_awareness": "x",
            "audience_profile": "x",
            "episode_number": 25,
        },
    )
    brief_id = create_resp.json()["id"]

    set_current_user("pm-1", {"production_manager"})
    resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_cannot_start_twice(async_client, db_session, set_current_user) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)

    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")

    resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_cannot_clear_editorial_before_legal(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")

    set_current_user("exec-1", {"executive_producer"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/editorial/clear", json={}
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_cannot_clear_management_before_editorial(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")

    set_current_user("legal-1", {"legal_team"})
    legal_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/legal/clear", json={}
    )
    assert legal_resp.status_code == 200

    set_current_user("exec-1", {"executive_producer"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/management/clear", json={}
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_wrong_role_cannot_clear_legal_gate(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")

    # production_manager has read access but not the legal_team role
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/legal/clear", json={}
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_legal_team_cannot_clear_editorial_gate(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")

    set_current_user("legal-1", {"legal_team"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/legal/clear", json={}
    )

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/editorial/clear", json={}
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_full_happy_path_clears_all_three_gates(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")

    set_current_user("legal-1", {"legal_team"})
    legal_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/legal/clear",
        json={"checklist_snapshot": {"defamation_review": "clear"}},
    )
    assert legal_resp.status_code == 200
    assert legal_resp.json()["cleared_by"] == "legal-1"

    set_current_user("exec-1", {"executive_producer"})
    editorial_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/editorial/clear", json={}
    )
    assert editorial_resp.status_code == 200

    management_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/management/clear", json={}
    )
    assert management_resp.status_code == 200

    final_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")
    assert all(g["status"] == "cleared" for g in final_resp.json())


@pytest.mark.asyncio
async def test_legal_rejection_halts_the_pipeline(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")

    set_current_user("legal-1", {"legal_team"})
    reject_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/legal/reject",
        json={"checklist_snapshot": {"reason": "potential defamation risk"}},
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "rejected"

    set_current_user("exec-1", {"executive_producer"})
    editorial_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/editorial/clear", json={}
    )
    assert editorial_resp.status_code == 409

    # legal gate itself is no longer actionable once rejected
    set_current_user("legal-1", {"legal_team"})
    retry_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/legal/clear", json={}
    )
    assert retry_resp.status_code == 409


@pytest.mark.asyncio
async def test_audit_entries_for_full_workflow(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    set_current_user("pm-1", {"production_manager"})
    start_resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")
    gates = start_resp.json()
    legal_gate_id = next(g["id"] for g in gates if g["gate"] == "legal")
    management_gate_id = next(g["id"] for g in gates if g["gate"] == "management")

    set_current_user("legal-1", {"legal_team"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/legal/clear", json={}
    )

    set_current_user("exec-1", {"executive_producer"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/editorial/clear", json={}
    )
    await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/management/clear", json={}
    )

    brief_audit = await _audit_entries_for(db_session, brief_id)
    assert any(e.action == "broadcast_approval.started" for e in brief_audit)
    start_entry = next(e for e in brief_audit if e.action == "broadcast_approval.started")
    assert start_entry.actor_sub == "pm-1"

    legal_audit = await _audit_entries_for(db_session, legal_gate_id)
    assert [e.action for e in legal_audit] == ["broadcast_approval.legal_cleared"]
    assert legal_audit[0].actor_sub == "legal-1"

    management_audit = await _audit_entries_for(db_session, management_gate_id)
    assert [e.action for e in management_audit] == ["broadcast_approval.management_cleared"]
    assert management_audit[0].actor_sub == "exec-1"
