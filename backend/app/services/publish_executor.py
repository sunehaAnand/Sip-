from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import PublishTarget

_DUE_STATUSES = (PublishJobStatus.QUEUED, PublishJobStatus.SCHEDULED)
_WEBHOOK_APPLICABLE_STATUSES = (PublishJobStatus.PUBLISHING,)


class PublishJobNotActionableError(Exception):
    pass


async def find_due_jobs(db: AsyncSession, *, now: datetime | None = None) -> list[PublishJob]:
    """QUEUED jobs are due immediately; SCHEDULED jobs are due once their
    scheduled_at has passed.
    """
    now = now or datetime.now(UTC)
    result = await db.execute(
        select(PublishJob).where(
            PublishJob.status.in_(_DUE_STATUSES),
            or_(PublishJob.scheduled_at.is_(None), PublishJob.scheduled_at <= now),
        )
    )
    return list(result.scalars().all())


async def get_publish_target(db: AsyncSession, job: PublishJob) -> PublishTarget | None:
    return await db.get(PublishTarget, job.publish_target_id)


async def mark_publishing(db: AsyncSession, job: PublishJob) -> PublishJob:
    job.status = PublishJobStatus.PUBLISHING
    await db.flush()
    await db.refresh(job)
    return job


async def mark_published(db: AsyncSession, job: PublishJob, *, external_ref: str) -> PublishJob:
    job.status = PublishJobStatus.PUBLISHED
    job.published_at = datetime.now(UTC)
    job.external_ref = external_ref
    job.last_error = None
    await db.flush()
    await db.refresh(job)
    return job


async def mark_failed(db: AsyncSession, job: PublishJob, *, error: str) -> PublishJob:
    job.status = PublishJobStatus.FAILED
    job.last_error = error
    await db.flush()
    await db.refresh(job)
    return job


async def record_retry_attempt(db: AsyncSession, job: PublishJob, *, error: str) -> PublishJob:
    """A transient failure (network error, platform 5xx) — increments
    retry_count for visibility but leaves status at PUBLISHING; the
    Celery task (app/workers/publish_executor_task.py) is what actually
    schedules the retry attempt.
    """
    job.retry_count += 1
    job.last_error = error
    await db.flush()
    await db.refresh(job)
    return job


async def apply_webhook_update(
    db: AsyncSession,
    job: PublishJob,
    *,
    status: str,
    external_ref: str | None,
    error: str | None,
) -> PublishJob:
    """A platform calling back asynchronously to report what actually
    happened. Only valid while the job is still PUBLISHING — applying a
    webhook to an already-terminal job (PUBLISHED/FAILED/CANCELLED) would
    silently rewrite history that other systems may have already acted on.
    """
    if job.status not in _WEBHOOK_APPLICABLE_STATUSES:
        raise PublishJobNotActionableError(
            f"Publish job {job.id} is {job.status.value}, cannot apply a webhook update to it"
        )

    if status == "published":
        return await mark_published(db, job, external_ref=external_ref or "")
    return await mark_failed(db, job, error=error or "Platform reported failure via webhook")
