"""POL-SIP-054: full M10/M11 broadcast approval and publishing
integration test.

Starts from an already fully-approved ShowBrief (same precondition as
POL-SIP-039/047/048's tests), drives M10's 3-gate broadcast approval
through the API, then M11's publish queue — confirming the
broadcast-cleared precondition POL-SIP-050 enforces is actually wired
up end to end, not just unit-tested in isolation. The platform publish
call itself is mocked (no real platform credentials exist in this
environment — see POL-SIP-051's credential_vault/publish_clients
commit message), with one transient failure forced in to exercise the
retry path for real. _execute() (the executor's core coroutine) is
awaited directly in this test's own event loop rather than going
through the sync Celery task wrapper, which needs its own asyncio.run()
per call — POL-SIP-051's tests already found that doesn't mix with an
already-running loop (or with itself, called twice in one process,
without careful engine-dispose handling). Each retry here is a
separate `_execute()` call, matching how Celery actually re-delivers a
retried task as an independent invocation in production.
"""
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.integrations import credential_vault, publish_clients
from app.integrations.f5_audit import AuditLogEntry
from app.integrations.publish_clients import PublishResult, PublishTransientError
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat
from app.workers.publish_executor_task import _execute


async def _audit_entries_for(db_session, entity_id: UUID | str) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _seed_pipeline_inputs(db_session) -> tuple[ContentItem, ShowFormat]:
    source = IntelligenceSource(
        name=f"Broadcast Publish Lifecycle Source {uuid4()}",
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
        external_id=f"broadcast-publish-item-{uuid4()}",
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
    """Same approval sequence as POL-SIP-032/039/047/048 — broadcast
    approval shouldn't start before a show clears M06.
    """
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
            "episode_number": 40,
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
async def test_full_broadcast_approval_and_publishing_lifecycle(
    async_client, db_session, set_current_user, monkeypatch
) -> None:
    item, fmt = await _seed_pipeline_inputs(db_session)
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, item, fmt)

    # --- M10: broadcast approval gate transitions ---------------------------
    set_current_user("pm-1", {"production_manager"})
    start_resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/broadcast-approvals")
    assert start_resp.status_code == 201
    gates = start_resp.json()
    assert [g["gate"] for g in gates] == ["legal", "editorial", "management"]
    legal_gate_id = next(g["id"] for g in gates if g["gate"] == "legal")

    # M11 is blocked until M10 clears — proven before driving any gates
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

    too_early_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": target_id,
            "version_file_ref": "s3://sip-files/masters/episode-40-master.mp4",
            "justification": "Lead story of the week",
        },
    )
    assert too_early_resp.status_code == 409

    # out-of-order gate clearance fails — editorial can't clear before legal
    set_current_user("exec-1", {"executive_producer"})
    out_of_order_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/editorial/clear", json={}
    )
    assert out_of_order_resp.status_code == 409

    set_current_user("legal-1", {"legal_team"})
    legal_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/legal/clear", json={}
    )
    assert legal_resp.status_code == 200

    set_current_user("exec-1", {"executive_producer"})
    editorial_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/editorial/clear", json={}
    )
    assert editorial_resp.status_code == 200
    management_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/broadcast-approvals/management/clear", json={}
    )
    assert management_resp.status_code == 200

    # --- M11: queue a publish job, now that M10 is fully cleared ------------
    set_current_user("dist-1", {"distribution_lead"})
    job_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": target_id,
            "version_file_ref": "s3://sip-files/masters/episode-40-master.mp4",
            "justification": "Lead story of the week, full panel discussion format",
        },
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["id"]
    assert job_resp.json()["status"] == "queued"

    # --- M11: platform publish mock + retry assertions -----------------------
    call_count = 0

    async def fake_resolve(vault_ref: str) -> str:
        return "resolved-token"

    async def fake_publish(target, job, *, credential):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise PublishTransientError("temporary network blip")
        return PublishResult(external_ref="yt-final-123", raw_response={"id": "yt-final-123"})

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(publish_clients, "publish", fake_publish)

    with pytest.raises(PublishTransientError):
        await _execute(job_id, retries=0)

    outcome = await _execute(job_id, retries=1)

    assert outcome == "published"
    assert call_count == 2

    final_job_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs/{job_id}"
    )
    assert final_job_resp.json()["status"] == "published"
    assert final_job_resp.json()["external_ref"] == "yt-final-123"
    assert final_job_resp.json()["retry_count"] == 1

    # --- F5 audit trail spans both M10 and M11 consistently -----------------
    broadcast_audit = await _audit_entries_for(db_session, brief_id)
    assert any(e.action == "broadcast_approval.started" for e in broadcast_audit)

    legal_audit = await _audit_entries_for(db_session, legal_gate_id)
    assert [e.action for e in legal_audit] == ["broadcast_approval.legal_cleared"]
    assert legal_audit[0].actor_sub == "legal-1"

    job_audit = await _audit_entries_for(db_session, job_id)
    assert [e.action for e in job_audit] == [
        "publish_job.created",
        "publish_job.publishing_started",
        "publish_job.publishing_started",
        "publish_job.published",
    ]
    assert job_audit[0].actor_sub == "dist-1"
    assert job_audit[-1].actor_sub == "system:publish-executor"
