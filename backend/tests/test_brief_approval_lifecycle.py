"""POL-SIP-032: full M05/M06 lifecycle integration test.

Brief creation (with AI draft assist) -> guest recommendation -> submit ->
content approval -> editorial approval -> management approval, verifying
the ShowBrief/ShowApproval state and the full F5 audit trail at every step.
Mocks F6 (AI) and F2 (notifications) at their boundaries — this test proves
the pipeline wiring, not the external providers.
"""
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import select

import app.services.brief_generation as brief_generation_module
import app.services.guest_recommendation as guest_recommendation_module
from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.guest_profile import GuestProfile, OnCameraComfort
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat
from app.models.trend_score import TrendScore


async def _audit_entries_for(db_session, entity_id: UUID | str) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _seed_pipeline_inputs(db_session) -> tuple[ContentItem, ShowFormat, GuestProfile]:
    """Everything upstream of M05: an ingested, classified, tagged, and
    trend-scored ContentItem; an active ShowFormat; a candidate guest.
    """
    source = IntelligenceSource(
        name="Lifecycle Test Source",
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
        external_id="lifecycle-item-1",
        body="Government unveils sweeping tax reform amid public debate.",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)
    await db_session.flush()

    tag = ContentTag(
        item_id=item.id,
        topic="Tax Reform",
        category="Politics",
        keywords=["tax", "reform", "policy", "budget", "economy"],
        sentiment="neutral",
        target_audience="general",
        complexity="intermediate",
        evergreen_score=5,
        show_suitability_score=80,
    )
    db_session.add(tag)

    score = TrendScore(
        item_id=item.id,
        search_volume_score=70,
        x_engagement_score=60,
        news_frequency_score=65,
        public_impact_score=85,
        national_importance_score=85,
        composite_score=72,
        scored_at=now,
    )
    db_session.add(score)

    show_format = ShowFormat(
        name="Panel Discussion",
        purpose="Multi-guest debate on a current topic",
        format_type="panel_discussion",
        ideal_duration_min=20,
        ideal_duration_max=35,
        guest_count_min=3,
        guest_count_max=5,
        best_for="Controversial topics needing multiple viewpoints",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(show_format)

    guest = GuestProfile(
        name="Dr. Asha Rao",
        title="Economist",
        domain_expertise=["taxation", "fiscal policy"],
        social_presence="50k followers on X",
        previous_appearances=3,
        on_camera_comfort=OnCameraComfort.HIGH,
        language_preference="English",
    )
    db_session.add(guest)

    await db_session.commit()
    return item, show_format, guest


@pytest.mark.asyncio
async def test_full_lifecycle_from_brief_creation_to_management_approval(
    async_client, db_session, monkeypatch, set_current_user
) -> None:
    item, show_format, guest = await _seed_pipeline_inputs(db_session)

    # --- Step 1: AI draft assist (mocked F6) ---------------------------
    async def fake_brief_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.brief_generate_v1"
        assert inputs["topic"] == "Tax Reform"
        return {
            "title": "Tax Reform: What It Means For You",
            "why_selected": "High public interest and direct financial impact",
            "why_now": "Reform was announced this week",
            "why_important": "Affects every taxpayer",
            "what_impact": "Viewers understand their new tax liability",
            "what_awareness": "Raises awareness of new compliance deadlines",
            "audience_profile": "Working professionals, 25-45",
            "segments": [
                {"name": "Intro", "duration_min": 3, "description": "Frame the reform"},
                {"name": "Panel Debate", "duration_min": 25, "description": "Discuss impact"},
                {"name": "Wrap-up", "duration_min": 4, "description": "Key takeaways"},
            ],
            "confidence": 85,
        }

    monkeypatch.setattr(brief_generation_module, "ai_call", fake_brief_ai_call)

    draft_resp = await async_client.post(
        "/api/v1/show-briefs/draft",
        json={
            "content_item_id": str(item.id),
            "format_id": str(show_format.id),
            "angle": "How the new tax slabs hit the middle class",
        },
    )
    assert draft_resp.status_code == 200
    draft = draft_resp.json()

    # --- Step 2: guest recommendation (mocked F6) -----------------------
    async def fake_guest_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.guest_recommend_v1"
        return {
            "ranked_guests": [
                {
                    "guest_id": str(guest.id),
                    "match_score": 92,
                    "justification": "Leading fiscal policy expert",
                }
            ],
            "confidence": 88,
        }

    monkeypatch.setattr(guest_recommendation_module, "ai_call", fake_guest_ai_call)

    guest_resp = await async_client.post(
        "/api/v1/guests/recommend",
        json={
            "topic": "Tax Reform",
            "episode_number": 12,
            "angle": "How the new tax slabs hit the middle class",
        },
    )
    assert guest_resp.status_code == 200
    assert guest_resp.json()["ranked_guests"][0]["guest"]["id"] == str(guest.id)

    # --- Step 3: create the brief from the reviewed AI draft ------------
    create_resp = await async_client.post(
        "/api/v1/show-briefs",
        json={
            "content_item_id": str(item.id),
            "format_id": str(show_format.id),
            "title": draft["title"],
            "topic": "Tax Reform",
            "angle": "How the new tax slabs hit the middle class",
            "why_selected": draft["why_selected"],
            "why_now": draft["why_now"],
            "why_important": draft["why_important"],
            "what_impact": draft["what_impact"],
            "what_awareness": draft["what_awareness"],
            "audience_profile": draft["audience_profile"],
            "episode_number": 12,
            "segments": draft["segments"],
        },
    )
    assert create_resp.status_code == 201
    brief = create_resp.json()
    brief_id = brief["id"]
    assert brief["status"] == "draft"
    assert len(brief["segments"]) == 3

    # --- Step 4: submit for approval -> 3 PENDING stages -----------------
    submit_resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")
    assert submit_resp.status_code == 200
    stages = submit_resp.json()
    assert [s["stage"] for s in stages] == ["content", "editorial", "management"]
    assert all(s["status"] == "pending" for s in stages)

    brief_after_submit = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert brief_after_submit.json()["status"] == "pending_approval"

    # --- Step 5: content_lead clears stage 1 -----------------------------
    content_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/approve",
        json={"checklist_snapshot": {"fact_checked": True, "sources_verified": True}},
    )
    assert content_resp.status_code == 200
    assert content_resp.json()["approved_by"] == "test-user"

    # --- Step 6: executive_producer clears stage 2 -----------------------
    set_current_user("exec-1", {"executive_producer"})
    editorial_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/editorial/approve", json={}
    )
    assert editorial_resp.status_code == 200

    brief_after_editorial = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert brief_after_editorial.json()["status"] == "pending_approval"  # not done yet

    # --- Step 7: executive_producer clears stage 3 (final) ----------------
    management_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/management/approve", json={}
    )
    assert management_resp.status_code == 200

    brief_final = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert brief_final.json()["status"] == "approved"

    approvals_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/approvals")
    assert all(a["status"] == "approved" for a in approvals_resp.json())

    # --- Step 8: the full F5 audit trail is internally consistent --------
    audit_entries = await _audit_entries_for(db_session, brief_id)
    audit_actions = [e.action for e in audit_entries]
    assert audit_actions == ["show_brief.created", "show_brief.submitted"]

    content_approval_id = content_resp.json()["id"]
    editorial_approval_id = editorial_resp.json()["id"]
    management_approval_id = management_resp.json()["id"]

    content_audit = await _audit_entries_for(db_session, content_approval_id)
    assert content_audit[0].action == "show_approval.content_approved"
    assert content_audit[0].actor_sub == "test-user"

    editorial_audit = await _audit_entries_for(db_session, editorial_approval_id)
    assert editorial_audit[0].action == "show_approval.editorial_approved"
    assert editorial_audit[0].actor_sub == "exec-1"

    management_audit = await _audit_entries_for(db_session, management_approval_id)
    assert management_audit[0].action == "show_approval.management_approved"
    assert management_audit[0].actor_sub == "exec-1"
    assert management_audit[0].after["show_brief_status"] == "approved"
