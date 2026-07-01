from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat


async def _audit_entries_for(db_session, entity_id) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _seed_pipeline_inputs(db_session) -> tuple[ContentItem, ShowFormat]:
    source = IntelligenceSource(
        name=f"Publish Job Test Source {uuid4()}",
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
        external_id=f"publish-job-item-{uuid4()}",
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
    await db_session.commit()
    return item, fmt


async def _create_and_fully_approve_brief(async_client, set_current_user, db_session) -> str:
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
            "episode_number": 30,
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


@pytest.mark.asyncio
async def test_cannot_queue_before_broadcast_gates_cleared(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": target_id,
            "version_file_ref": "s3://sip-files/masters/episode-30-master.mp4",
            "justification": "Lead story of the week, full panel discussion format",
        },
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_queues_a_job_once_broadcast_cleared(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    await _clear_all_broadcast_gates(async_client, set_current_user, brief_id)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": target_id,
            "version_file_ref": "s3://sip-files/masters/episode-30-master.mp4",
            "justification": "Lead story of the week, full panel discussion format",
        },
    )
    assert resp.status_code == 201
    job = resp.json()
    assert job["status"] == "queued"
    assert job["scheduled_at"] is None

    audit_entries = await _audit_entries_for(db_session, job["id"])
    assert [e.action for e in audit_entries] == ["publish_job.created"]


@pytest.mark.asyncio
async def test_queuing_with_scheduled_at_sets_scheduled_status(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    await _clear_all_broadcast_gates(async_client, set_current_user, brief_id)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    scheduled_at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": target_id,
            "version_file_ref": "s3://sip-files/masters/episode-30-master.mp4",
            "justification": "Scheduled for tomorrow's prime slot",
            "scheduled_at": scheduled_at,
        },
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "scheduled"


@pytest.mark.asyncio
async def test_inactive_target_returns_409(async_client, db_session, set_current_user) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    await _clear_all_broadcast_gates(async_client, set_current_user, brief_id)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    await async_client.patch(f"/api/v1/publish-targets/{target_id}", json={"active": False})

    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": target_id,
            "version_file_ref": "s3://sip-files/masters/episode-30-master.mp4",
            "justification": "x",
        },
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_nonexistent_target_returns_404(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    await _clear_all_broadcast_gates(async_client, set_current_user, brief_id)

    set_current_user("dist-1", {"distribution_lead"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": str(uuid4()),
            "version_file_ref": "s3://sip-files/masters/episode-30-master.mp4",
            "justification": "x",
        },
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cancel_queued_job_then_cannot_cancel_again(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    await _clear_all_broadcast_gates(async_client, set_current_user, brief_id)
    target_id = await _create_publish_target(async_client, set_current_user)

    set_current_user("dist-1", {"distribution_lead"})
    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs",
        json={
            "publish_target_id": target_id,
            "version_file_ref": "s3://sip-files/masters/episode-30-master.mp4",
            "justification": "x",
        },
    )
    job_id = create_resp.json()["id"]

    cancel_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs/{job_id}/cancel"
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    retry_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/publish-jobs/{job_id}/cancel"
    )
    assert retry_resp.status_code == 409


@pytest.mark.asyncio
async def test_list_jobs_for_brief(async_client, db_session, set_current_user) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    await _clear_all_broadcast_gates(async_client, set_current_user, brief_id)
    youtube_target_id = await _create_publish_target(async_client, set_current_user)
    instagram_target_id = await _create_publish_target(
        async_client, set_current_user, platform="instagram", account_identifier=f"ig-{uuid4()}"
    )

    set_current_user("dist-1", {"distribution_lead"})
    for target_id in (youtube_target_id, instagram_target_id):
        await async_client.post(
            f"/api/v1/show-briefs/{brief_id}/publish-jobs",
            json={
                "publish_target_id": target_id,
                "version_file_ref": "s3://sip-files/masters/episode-30-master.mp4",
                "justification": "x",
            },
        )

    resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/publish-jobs")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access_publish_jobs(
    async_client, db_session, set_current_user
) -> None:
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, db_session)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/publish-jobs")
    assert resp.status_code == 403
