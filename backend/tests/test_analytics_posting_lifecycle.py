"""POL-SIP-062: full M12/M13 analytics and posting decision integration
test.

Starts from a broadcast-cleared ShowBrief (same M06->M10 precondition as
POL-SIP-054's test) and drives M12's posting decision (standard +
override-approval) through the API, then M11 queue/execute to a
PUBLISHED job, then M13's snapshot ingestion, F8 embed token, and AI
narrative — confirming the whole chain from "decision to post" through
"AI explains how it went" actually connects, not just each piece in
isolation (posting decision: POL-SIP-055; ingestion: POL-SIP-056;
weekly dashboard: POL-SIP-057; F8 embed: POL-SIP-058; AI insights:
POL-SIP-059). Mocks the platform publish/fetch calls and the F6 AI
call, same as every other integration test touching those — no real
credentials exist in this environment.
"""
import random
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import pytest
from jose import jwt
from sqlalchemy import select

import app.services.performance_insights as perf_insights_module
from app.core.config import settings
from app.integrations import analytics_clients, credential_vault, publish_clients
from app.integrations.analytics_clients import RawMetrics
from app.integrations.f5_audit import AuditLogEntry
from app.integrations.publish_clients import PublishResult
from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob
from app.models.show_format import ShowFormat
from app.workers.analytics_ingestion_task import _run as run_analytics_ingestion
from app.workers.publish_executor_task import _execute as execute_publish_job

IST = ZoneInfo("Asia/Kolkata")


def _unique_monday() -> date:
    base = date(2035, 1, 1)  # a Monday, a different base year than other test files
    return base + timedelta(weeks=random.randint(0, 200_000))


async def _audit_entries_for(db_session, entity_id: UUID | str) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _seed_pipeline_inputs(db_session) -> tuple[ContentItem, ShowFormat]:
    source = IntelligenceSource(
        name=f"Analytics Posting Lifecycle Source {uuid4()}",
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
        external_id=f"analytics-posting-item-{uuid4()}",
        body="Government unveils sweeping tax reform amid public debate.",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name=f"Panel Discussion {uuid4()}",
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
    db_session.add(fmt)
    await db_session.commit()
    return item, fmt


async def _create_and_fully_approve_brief(async_client, set_current_user, item, fmt) -> str:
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
            "episode_number": 50,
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
    return brief_id


async def _clear_all_broadcast_gates(async_client, set_current_user, brief_id: str) -> None:
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")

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


@pytest.mark.asyncio
async def test_full_analytics_and_posting_decision_lifecycle(
    async_client, db_session, set_current_user, monkeypatch
) -> None:
    week_start = _unique_monday()
    published_at = datetime.combine(week_start, time.min, tzinfo=IST) + timedelta(hours=2)

    item, fmt = await _seed_pipeline_inputs(db_session)
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, item, fmt)
    await _clear_all_broadcast_gates(async_client, set_current_user, brief_id)

    # --- M11: publish target ------------------------------------------------
    set_current_user("dist-1", {"distribution_lead"})
    target_resp = await async_client.post(
        "/api/v1/publish-targets",
        json={
            "name": f"Politikos Main YouTube {uuid4()}",
            "platform": "youtube",
            "account_identifier": f"UC{uuid4()}",
            "credential_vault_ref": "secretsmanager:sip/publish-targets/youtube-main",
        },
    )
    assert target_resp.status_code == 201
    target_id = target_resp.json()["id"]

    # --- M12: posting decision — standard, then an override that needs review
    standard_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/posting-decisions",
        json={
            "publish_target_id": target_id,
            "justification": "breaking_news",
            "reason": "Tax reform announced this week, posting immediately",
            "planned_post_time": published_at.isoformat(),
            "is_override": False,
        },
    )
    assert standard_resp.status_code == 201
    assert standard_resp.json()["status"] == "approved"

    override_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/posting-decisions",
        json={
            "publish_target_id": target_id,
            "justification": "audience_engagement",
            "reason": "Posting outside our usual evening slot for reach",
            "planned_post_time": published_at.isoformat(),
            "is_override": True,
        },
    )
    assert override_resp.status_code == 201
    assert override_resp.json()["status"] == "pending_override"
    decision_id = override_resp.json()["id"]

    set_current_user("exec-1", {"executive_producer"})
    review_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/posting-decisions/{decision_id}/override/approve"
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["status"] == "override_approved"

    # --- M11: queue and execute the publish job ------------------------------
    set_current_user("dist-1", {"distribution_lead"})
    job_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": target_id,
            "version_file_ref": "s3://sip-files/masters/episode-50-master.mp4",
            "justification": "Lead story of the week",
        },
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["id"]

    async def fake_resolve_credential(vault_ref: str) -> str:
        return "resolved-token"

    async def fake_publish(target, job, *, credential):
        return PublishResult(external_ref="yt-final-50", raw_response={"id": "yt-final-50"})

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve_credential)
    monkeypatch.setattr(publish_clients, "publish", fake_publish)

    outcome = await execute_publish_job(job_id, retries=0)
    assert outcome == "published"

    # Backdate published_at to fall inside this test's week — the executor
    # sets it to "now" on publish, which won't necessarily land in our
    # randomly chosen week.
    job_row = await db_session.get(PublishJob, UUID(job_id))
    assert job_row is not None
    job_row.published_at = published_at
    await db_session.commit()

    # --- M13: snapshot ingestion ---------------------------------------------
    # find_jobs_needing_snapshot scans every PUBLISHED job within the
    # freshness window globally, not just this test's — other test files'
    # leftover jobs in this same, not-rolled-back Postgres DB are due too,
    # so this fake must tolerate being called for jobs other than this
    # test's own (only this test's resulting snapshot is asserted on below).
    async def fake_fetch_metrics(platform, *, external_ref, credential):
        return RawMetrics(reach=8000, watch_time_pct=55, retention_rate=40, shares=30, comments=12)

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve_credential)
    monkeypatch.setattr(analytics_clients, "fetch_metrics", fake_fetch_metrics)

    recorded = await run_analytics_ingestion()
    assert recorded >= 1

    snapshot = await db_session.scalar(
        select(AnalyticsSnapshot).where(AnalyticsSnapshot.publish_job_id == UUID(job_id))
    )
    assert snapshot is not None
    assert snapshot.reach == 8000

    # --- M13: F8 Metabase embed token -----------------------------------------
    monkeypatch.setattr(settings, "metabase_secret_key", "test-secret")
    set_current_user("analytics-1", {"analytics_lead"})
    embed_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/analytics/embed-url")
    assert embed_resp.status_code == 200
    token = embed_resp.json()["embed_url"].split("/embed/dashboard/")[1].split("#")[0]
    payload = jwt.decode(token, "test-secret", algorithms=["HS256"])
    assert payload["params"] == {"show_brief_id": [brief_id]}

    # --- M13: AI narrative schema validation ----------------------------------
    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.perf_insights_v1"
        assert inputs["reach"] == 8000
        return {
            "narrative": "Strong reach driven by breaking-news timing.",
            "recommendations": ["Post earlier next time", "Reuse this topic angle", "Add a poll"],
            "confidence": 88,
        }

    monkeypatch.setattr(perf_insights_module, "ai_call", fake_ai_call)

    insights_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief_id}/performance-insights",
        params={"week_start": week_start.isoformat()},
    )
    assert insights_resp.status_code == 200
    body = insights_resp.json()
    assert isinstance(body["narrative"], str) and body["narrative"]
    assert isinstance(body["recommendations"], list)
    assert len(body["recommendations"]) == 3
    assert isinstance(body["confidence"], int)

    # --- F5 audit trail spans M12 and M11 -------------------------------------
    decision_audit = await _audit_entries_for(db_session, decision_id)
    assert [e.action for e in decision_audit] == [
        "posting_decision.created",
        "posting_decision.override_approved",
    ]
    assert decision_audit[0].actor_sub == "dist-1"
    assert decision_audit[1].actor_sub == "exec-1"

    job_audit = await _audit_entries_for(db_session, job_id)
    assert [e.action for e in job_audit] == [
        "publish_job.created",
        "publish_job.publishing_started",
        "publish_job.published",
    ]
    assert job_audit[0].actor_sub == "dist-1"
    assert job_audit[-1].actor_sub == "system:publish-executor"
