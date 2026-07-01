from datetime import UTC, datetime, timedelta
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
        name=f"Posting Decision Test Source {uuid4()}",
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
        external_id=f"posting-decision-item-{uuid4()}",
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


async def _create_publish_target(async_client, set_current_user, **overrides) -> str:
    set_current_user("dist-1", {"distribution_lead"})
    payload = {
        "name": f"Politikos Main YouTube {uuid4()}",
        "platform": "youtube",
        "account_identifier": f"UC{uuid4()}",
        "credential_vault_ref": "secretsmanager:sip/publish-targets/youtube-main",
    }
    payload.update(overrides)
    resp = await async_client.post("/api/v1/publish-targets", json=payload)
    assert resp.status_code == 201
    return resp.json()["id"]


def _decision_payload(target_id: str, **overrides) -> dict:
    data = {
        "publish_target_id": target_id,
        "justification": "breaking_news",
        "reason": "Tax reform breaking this week, posting immediately for reach",
        "planned_post_time": (datetime.now(UTC) + timedelta(hours=2)).isoformat(),
        "is_override": False,
    }
    data.update(overrides)
    return data


@pytest.mark.asyncio
async def test_standard_decision_is_approved_immediately(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions",
        json=_decision_payload(target_id),
    )
    assert resp.status_code == 201
    decision = resp.json()
    assert decision["status"] == "approved"
    assert decision["decided_by"] == "dist-1"
    assert decision["override_reviewed_by"] is None

    audit_entries = await _audit_entries_for(db_session, decision["id"])
    assert [e.action for e in audit_entries] == ["posting_decision.created"]


@pytest.mark.asyncio
async def test_override_decision_starts_pending_review(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions",
        json=_decision_payload(target_id, is_override=True),
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "pending_override"


@pytest.mark.asyncio
async def test_distribution_lead_cannot_review_their_own_override(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions",
        json=_decision_payload(target_id, is_override=True),
    )
    decision_id = create_resp.json()["id"]

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions/{decision_id}/override/approve"
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_executive_producer_approves_override(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions",
        json=_decision_payload(target_id, is_override=True),
    )
    decision_id = create_resp.json()["id"]

    set_current_user("exec-1", {"executive_producer"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions/{decision_id}/override/approve"
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "override_approved"
    assert resp.json()["override_reviewed_by"] == "exec-1"
    assert resp.json()["override_reviewed_at"] is not None

    audit_entries = await _audit_entries_for(db_session, decision_id)
    assert [e.action for e in audit_entries] == [
        "posting_decision.created",
        "posting_decision.override_approved",
    ]


@pytest.mark.asyncio
async def test_executive_producer_rejects_override(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions",
        json=_decision_payload(target_id, is_override=True),
    )
    decision_id = create_resp.json()["id"]

    set_current_user("exec-1", {"executive_producer"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions/{decision_id}/override/reject"
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "override_rejected"


@pytest.mark.asyncio
async def test_cannot_review_a_non_override_decision(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions",
        json=_decision_payload(target_id, is_override=False),
    )
    decision_id = create_resp.json()["id"]

    set_current_user("exec-1", {"executive_producer"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions/{decision_id}/override/approve"
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_cannot_review_an_already_reviewed_override(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions",
        json=_decision_payload(target_id, is_override=True),
    )
    decision_id = create_resp.json()["id"]

    set_current_user("exec-1", {"executive_producer"})
    await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions/{decision_id}/override/approve"
    )

    retry_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions/{decision_id}/override/reject"
    )
    assert retry_resp.status_code == 409


@pytest.mark.asyncio
async def test_nonexistent_target_returns_404(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("dist-1", {"distribution_lead"})

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/posting-decisions",
        json=_decision_payload(str(uuid4())),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_decisions_for_brief(async_client, db_session, set_current_user) -> None:
    brief = await _make_show_brief(db_session)
    youtube_target_id = await _create_publish_target(async_client, set_current_user)
    instagram_target_id = await _create_publish_target(
        async_client, set_current_user, platform="instagram", account_identifier=f"ig-{uuid4()}"
    )

    set_current_user("dist-1", {"distribution_lead"})
    for target_id in (youtube_target_id, instagram_target_id):
        await async_client.post(
            f"/api/v1/show-briefs/{brief.id}/posting-decisions",
            json=_decision_payload(target_id),
        )

    resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/posting-decisions")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/posting-decisions")
    assert resp.status_code == 403
