from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import select

import app.services.approval_notifications as notif_module
from app.core.config import RoleContact, settings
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


def _brief_payload(content_item_id: str, format_id: str) -> dict:
    return {
        "content_item_id": content_item_id,
        "format_id": format_id,
        "title": "Budget Battle",
        "topic": "Union Budget 2026",
        "angle": "Middle class impact",
        "why_selected": "High public interest",
        "why_now": "Announced this week",
        "why_important": "Affects every taxpayer",
        "what_impact": "Viewers understand new liability",
        "what_awareness": "Raises awareness of deadlines",
        "audience_profile": "Working professionals, 25-45",
        "episode_number": 1,
    }


async def _create_and_submit_brief(async_client, db_session) -> str:
    source = IntelligenceSource(
        name="Approval Test Source",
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
        external_id="approval-test-item",
        body="content body",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name="Panel Discussion",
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

    create_resp = await async_client.post(
        "/api/v1/show-briefs", json=_brief_payload(str(item.id), str(fmt.id))
    )
    brief_id = create_resp.json()["id"]
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")
    return brief_id


@pytest.mark.asyncio
async def test_submit_creates_three_pending_stages_in_order(async_client, db_session) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)

    resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/approvals")
    assert resp.status_code == 200
    stages = resp.json()
    assert [s["stage"] for s in stages] == ["content", "editorial", "management"]
    assert all(s["status"] == "pending" for s in stages)


@pytest.mark.asyncio
async def test_cannot_approve_editorial_before_content(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)

    set_current_user("exec-1", {"executive_producer"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/editorial/approve", json={}
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_cannot_approve_management_before_editorial(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)

    content_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/approve", json={}
    )
    assert content_resp.status_code == 200

    set_current_user("exec-1", {"executive_producer"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/management/approve", json={}
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_content_lead_cannot_approve_editorial_stage(
    async_client, db_session
) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/approvals/content/approve", json={})

    # async_client is still content_lead — wrong role for the editorial stage.
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/editorial/approve", json={}
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_executive_producer_cannot_approve_content_stage(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)

    set_current_user("exec-1", {"executive_producer"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/approve", json={}
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_full_happy_path_reaches_approved(async_client, db_session, set_current_user) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)

    content_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/approve",
        json={"checklist_snapshot": {"fact_checked": True}},
    )
    assert content_resp.status_code == 200
    assert content_resp.json()["approved_by"] == "test-user"

    set_current_user("exec-1", {"executive_producer"})
    editorial_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/editorial/approve", json={}
    )
    assert editorial_resp.status_code == 200

    brief_after_editorial = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert brief_after_editorial.json()["status"] == "pending_approval"  # not done yet

    management_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/management/approve", json={}
    )
    assert management_resp.status_code == 200

    brief_after_management = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert brief_after_management.json()["status"] == "approved"


@pytest.mark.asyncio
async def test_rejection_at_any_stage_halts_the_pipeline(async_client, db_session) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)

    reject_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/reject",
        json={"checklist_snapshot": {"reason": "needs more sourcing"}},
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "rejected"

    brief_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert brief_resp.json()["status"] == "rejected"

    # Stage is no longer actionable once rejected.
    retry_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/approve", json={}
    )
    assert retry_resp.status_code == 409


@pytest.mark.asyncio
async def test_cannot_submit_brief_that_is_not_draft(async_client, db_session) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)

    resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_audit_entries_for_full_workflow(async_client, db_session, set_current_user) -> None:
    brief_id = await _create_and_submit_brief(async_client, db_session)

    content_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/approve", json={}
    )
    content_approval_id = content_resp.json()["id"]

    set_current_user("exec-1", {"executive_producer"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/approvals/editorial/approve", json={})
    management_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/management/approve", json={}
    )
    management_approval_id = management_resp.json()["id"]

    content_entries = await _audit_entries_for(db_session, content_approval_id)
    assert any(e.action == "show_approval.content_approved" for e in content_entries)
    content_entry = next(
        e for e in content_entries if e.action == "show_approval.content_approved"
    )
    assert content_entry.actor_sub == "test-user"

    management_entries = await _audit_entries_for(db_session, management_approval_id)
    management_entry = next(
        e for e in management_entries if e.action == "show_approval.management_approved"
    )
    assert management_entry.actor_sub == "exec-1"
    assert management_entry.after["show_brief_status"] == "approved"


@pytest.mark.asyncio
async def test_submit_and_reject_fire_real_notifications_through_the_api(
    async_client, db_session, monkeypatch
) -> None:
    monkeypatch.setattr(
        settings,
        "notification_recipients",
        {"content_lead": RoleContact(email="lead@politikos.in")},
    )
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    source = IntelligenceSource(
        name="Notification API Test Source",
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
        external_id="notif-api-item",
        body="content body",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name="Panel Discussion",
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

    create_resp = await async_client.post(
        "/api/v1/show-briefs", json=_brief_payload(str(item.id), str(fmt.id))
    )
    brief_id = create_resp.json()["id"]

    await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")
    assert len(email_calls) == 1  # submission notifies content_lead (stage 1 owner)

    await async_client.post(f"/api/v1/show-briefs/{brief_id}/approvals/content/reject", json={})
    assert len(email_calls) == 2  # rejection notifies content_lead (brief owner role)
    assert "rejected" in email_calls[1]["subject"]
