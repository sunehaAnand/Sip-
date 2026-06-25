from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.publish_executor import (
    PublishJobNotActionableError,
    apply_webhook_update,
    find_due_jobs,
    mark_failed,
    mark_published,
    mark_publishing,
    record_retry_attempt,
)


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Publish Executor Test Source {uuid4()}",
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
        external_id=f"publish-executor-item-{uuid4()}",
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


async def _make_target(db_session) -> PublishTarget:
    target = PublishTarget(
        name=f"Target {uuid4()}",
        platform=Platform.YOUTUBE,
        account_identifier=f"UC{uuid4()}",
        credential_vault_ref="secretsmanager:sip/x",
        active=True,
    )
    db_session.add(target)
    await db_session.commit()
    return target


async def _make_job(db_session, *, status, scheduled_at=None) -> PublishJob:
    brief = await _make_show_brief(db_session)
    target = await _make_target(db_session)
    job = PublishJob(
        show_brief_id=brief.id,
        publish_target_id=target.id,
        version_file_ref="s3://sip-files/masters/ep1-master.mp4",
        justification="x",
        status=status,
        scheduled_at=scheduled_at,
    )
    db_session.add(job)
    await db_session.commit()
    return job


@pytest.mark.asyncio
async def test_queued_job_is_always_due(db_session) -> None:
    job = await _make_job(db_session, status=PublishJobStatus.QUEUED)

    due = await find_due_jobs(db_session)

    assert job.id in [j.id for j in due]


@pytest.mark.asyncio
async def test_scheduled_job_in_the_future_is_not_due(db_session) -> None:
    now = datetime.now(UTC)
    job = await _make_job(
        db_session, status=PublishJobStatus.SCHEDULED, scheduled_at=now + timedelta(hours=1)
    )

    due = await find_due_jobs(db_session, now=now)

    assert job.id not in [j.id for j in due]


@pytest.mark.asyncio
async def test_scheduled_job_in_the_past_is_due(db_session) -> None:
    now = datetime.now(UTC)
    job = await _make_job(
        db_session, status=PublishJobStatus.SCHEDULED, scheduled_at=now - timedelta(minutes=1)
    )

    due = await find_due_jobs(db_session, now=now)

    assert job.id in [j.id for j in due]


@pytest.mark.asyncio
async def test_published_and_cancelled_jobs_are_never_due(db_session) -> None:
    published = await _make_job(db_session, status=PublishJobStatus.PUBLISHED)
    cancelled = await _make_job(db_session, status=PublishJobStatus.CANCELLED)

    due_ids = [j.id for j in await find_due_jobs(db_session)]

    assert published.id not in due_ids
    assert cancelled.id not in due_ids


@pytest.mark.asyncio
async def test_mark_publishing_then_published_sets_external_ref(db_session) -> None:
    job = await _make_job(db_session, status=PublishJobStatus.QUEUED)

    await mark_publishing(db_session, job)
    assert job.status is PublishJobStatus.PUBLISHING

    await mark_published(db_session, job, external_ref="yt-123")
    assert job.status is PublishJobStatus.PUBLISHED
    assert job.external_ref == "yt-123"
    assert job.published_at is not None


@pytest.mark.asyncio
async def test_mark_failed_sets_last_error(db_session) -> None:
    job = await _make_job(db_session, status=PublishJobStatus.PUBLISHING)

    await mark_failed(db_session, job, error="platform rejected the request")

    assert job.status is PublishJobStatus.FAILED
    assert job.last_error == "platform rejected the request"


@pytest.mark.asyncio
async def test_record_retry_attempt_increments_count_without_changing_status(db_session) -> None:
    job = await _make_job(db_session, status=PublishJobStatus.PUBLISHING)

    await record_retry_attempt(db_session, job, error="timeout")
    await record_retry_attempt(db_session, job, error="timeout again")

    assert job.retry_count == 2
    assert job.last_error == "timeout again"
    assert job.status is PublishJobStatus.PUBLISHING


@pytest.mark.asyncio
async def test_webhook_update_published_while_publishing(db_session) -> None:
    job = await _make_job(db_session, status=PublishJobStatus.PUBLISHING)

    updated = await apply_webhook_update(
        db_session, job, status="published", external_ref="yt-999", error=None
    )

    assert updated.status is PublishJobStatus.PUBLISHED
    assert updated.external_ref == "yt-999"


@pytest.mark.asyncio
async def test_webhook_update_failed_while_publishing(db_session) -> None:
    job = await _make_job(db_session, status=PublishJobStatus.PUBLISHING)

    updated = await apply_webhook_update(
        db_session, job, status="failed", external_ref=None, error="rejected downstream"
    )

    assert updated.status is PublishJobStatus.FAILED
    assert updated.last_error == "rejected downstream"


@pytest.mark.asyncio
async def test_webhook_update_rejected_on_terminal_job(db_session) -> None:
    job = await _make_job(db_session, status=PublishJobStatus.PUBLISHED)

    with pytest.raises(PublishJobNotActionableError):
        await apply_webhook_update(
            db_session, job, status="published", external_ref="late", error=None
        )
