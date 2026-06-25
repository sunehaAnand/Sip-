from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.core.config import settings
from app.integrations.analytics_clients import RawMetrics
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.analytics_ingestion import (
    find_jobs_needing_snapshot,
    get_latest_snapshot,
    list_snapshots_for_job,
    record_snapshot,
)


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Analytics Ingestion Test Source {uuid4()}",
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
        external_id=f"analytics-ingestion-item-{uuid4()}",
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
    await db_session.commit()
    return brief


async def _make_target(db_session, *, platform=Platform.YOUTUBE) -> PublishTarget:
    target = PublishTarget(
        name=f"Target {uuid4()}",
        platform=platform,
        account_identifier=f"acct-{uuid4()}",
        credential_vault_ref="secretsmanager:sip/x",
        active=True,
    )
    db_session.add(target)
    await db_session.commit()
    return target


async def _make_job(
    db_session, *, status, published_at=None, target=None
) -> tuple[PublishJob, PublishTarget]:
    brief = await _make_show_brief(db_session)
    target = target or await _make_target(db_session)
    job = PublishJob(
        show_brief_id=brief.id,
        publish_target_id=target.id,
        version_file_ref="s3://sip-files/masters/ep1-master.mp4",
        justification="x",
        status=status,
        published_at=published_at,
        external_ref="yt-123" if status is PublishJobStatus.PUBLISHED else None,
    )
    db_session.add(job)
    await db_session.commit()
    return job, target


@pytest.mark.asyncio
async def test_published_job_on_supported_platform_within_window_is_due(db_session) -> None:
    now = datetime.now(UTC)
    job, _ = await _make_job(
        db_session, status=PublishJobStatus.PUBLISHED, published_at=now - timedelta(days=1)
    )

    due = await find_jobs_needing_snapshot(db_session, now=now)

    assert job.id in [j.id for j, _ in due]


@pytest.mark.asyncio
async def test_published_job_outside_freshness_window_is_not_due(db_session) -> None:
    now = datetime.now(UTC)
    job, _ = await _make_job(
        db_session, status=PublishJobStatus.PUBLISHED, published_at=now - timedelta(days=60)
    )

    due = await find_jobs_needing_snapshot(db_session, now=now)

    assert job.id not in [j.id for j, _ in due]


@pytest.mark.asyncio
async def test_non_published_job_is_not_due(db_session) -> None:
    job, _ = await _make_job(db_session, status=PublishJobStatus.QUEUED)

    due = await find_jobs_needing_snapshot(db_session)

    assert job.id not in [j.id for j, _ in due]


@pytest.mark.asyncio
async def test_published_job_on_unsupported_platform_is_not_due(db_session) -> None:
    now = datetime.now(UTC)
    target = await _make_target(db_session, platform=Platform.TELEGRAM)
    job, _ = await _make_job(
        db_session,
        status=PublishJobStatus.PUBLISHED,
        published_at=now - timedelta(days=1),
        target=target,
    )

    due = await find_jobs_needing_snapshot(db_session, now=now)

    assert job.id not in [j.id for j, _ in due]


@pytest.mark.asyncio
async def test_freshness_window_respects_config(db_session, monkeypatch) -> None:
    monkeypatch.setattr(settings, "analytics_freshness_window_days", 5)
    now = datetime.now(UTC)
    job, _ = await _make_job(
        db_session, status=PublishJobStatus.PUBLISHED, published_at=now - timedelta(days=6)
    )

    due = await find_jobs_needing_snapshot(db_session, now=now)

    assert job.id not in [j.id for j, _ in due]


@pytest.mark.asyncio
async def test_record_and_list_and_latest_snapshot(db_session) -> None:
    job, _ = await _make_job(
        db_session, status=PublishJobStatus.PUBLISHED, published_at=datetime.now(UTC)
    )

    older = await record_snapshot(
        db_session,
        job.id,
        RawMetrics(reach=100, comments=1),
        captured_at=datetime.now(UTC) - timedelta(days=1),
    )
    newer = await record_snapshot(
        db_session,
        job.id,
        RawMetrics(reach=500, comments=5),
        captured_at=datetime.now(UTC),
    )

    snapshots = await list_snapshots_for_job(db_session, job.id)
    assert [s.id for s in snapshots] == [older.id, newer.id]

    latest = await get_latest_snapshot(db_session, job.id)
    assert latest is not None
    assert latest.id == newer.id
    assert latest.reach == 500


@pytest.mark.asyncio
async def test_latest_snapshot_is_none_when_no_snapshots_exist(db_session) -> None:
    job, _ = await _make_job(db_session, status=PublishJobStatus.PUBLISHED)

    latest = await get_latest_snapshot(db_session, job.id)

    assert latest is None
