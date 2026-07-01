from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat


async def _make_published_job(db_session) -> PublishJob:
    source = IntelligenceSource(
        name=f"Analytics Endpoint Test Source {uuid4()}",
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
        external_id=f"analytics-endpoint-item-{uuid4()}",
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
        status=ShowBriefStatus.APPROVED,
        created_by="test-user",
    )
    db_session.add(brief)
    await db_session.flush()

    target = PublishTarget(
        name=f"Target {uuid4()}",
        platform=Platform.YOUTUBE,
        account_identifier=f"acct-{uuid4()}",
        credential_vault_ref="secretsmanager:sip/x",
        active=True,
    )
    db_session.add(target)
    await db_session.flush()

    job = PublishJob(
        show_brief_id=brief.id,
        publish_target_id=target.id,
        version_file_ref="s3://sip-files/masters/ep1-master.mp4",
        justification="x",
        status=PublishJobStatus.PUBLISHED,
        published_at=now,
        external_ref="yt-123",
    )
    db_session.add(job)
    await db_session.commit()
    return job


@pytest.mark.asyncio
async def test_distribution_lead_can_list_and_get_latest_snapshot(
    async_client, db_session, set_current_user
) -> None:
    job = await _make_published_job(db_session)
    older = AnalyticsSnapshot(
        publish_job_id=job.id,
        reach=100,
        watch_time_pct=0,
        retention_rate=0,
        shares=1,
        comments=1,
        ctr=0,
        new_followers=0,
        captured_at=datetime.now(UTC) - timedelta(days=1),
    )
    newer = AnalyticsSnapshot(
        publish_job_id=job.id,
        reach=500,
        watch_time_pct=0,
        retention_rate=0,
        shares=5,
        comments=5,
        ctr=0,
        new_followers=2,
        captured_at=datetime.now(UTC),
    )
    db_session.add_all([older, newer])
    await db_session.commit()

    set_current_user("dist-1", {"distribution_lead"})
    list_resp = await async_client.get(
        f"/api/v1/show-briefs/{job.show_brief_id}/publish-jobs/{job.id}/analytics-snapshots"
    )
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 2

    latest_resp = await async_client.get(
        f"/api/v1/show-briefs/{job.show_brief_id}/publish-jobs/{job.id}"
        "/analytics-snapshots/latest"
    )
    assert latest_resp.status_code == 200
    assert latest_resp.json()["reach"] == 500


@pytest.mark.asyncio
async def test_analytics_lead_can_read(async_client, db_session, set_current_user) -> None:
    job = await _make_published_job(db_session)
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(
        f"/api/v1/show-briefs/{job.show_brief_id}/publish-jobs/{job.id}/analytics-snapshots"
    )
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_latest_returns_404_when_no_snapshots_exist(
    async_client, db_session, set_current_user
) -> None:
    job = await _make_published_job(db_session)
    set_current_user("dist-1", {"distribution_lead"})

    resp = await async_client.get(
        f"/api/v1/show-briefs/{job.show_brief_id}/publish-jobs/{job.id}"
        "/analytics-snapshots/latest"
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access(
    async_client, db_session, set_current_user
) -> None:
    job = await _make_published_job(db_session)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.get(
        f"/api/v1/show-briefs/{job.show_brief_id}/publish-jobs/{job.id}/analytics-snapshots"
    )
    assert resp.status_code == 403
