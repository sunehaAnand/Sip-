from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.integrations.analytics_clients import SUPPORTED_PLATFORMS, RawMetrics
from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import PublishTarget


async def find_jobs_needing_snapshot(
    db: AsyncSession, *, now: datetime | None = None
) -> list[tuple[PublishJob, PublishTarget]]:
    """PUBLISHED jobs, on a supported platform, published within the
    freshness window — see config.py's analytics_freshness_window_days
    for why this doesn't poll every published job forever.
    """
    now = now or datetime.now(UTC)
    cutoff = now - timedelta(days=settings.analytics_freshness_window_days)

    result = await db.execute(
        select(PublishJob, PublishTarget)
        .join(PublishTarget, PublishJob.publish_target_id == PublishTarget.id)
        .where(
            PublishJob.status == PublishJobStatus.PUBLISHED,
            PublishJob.published_at.is_not(None),
            PublishJob.published_at >= cutoff,
        )
    )
    return [
        (job, target)
        for job, target in result.all()
        if target.platform in SUPPORTED_PLATFORMS
    ]


async def list_snapshots_for_job(db: AsyncSession, publish_job_id: UUID) -> list[AnalyticsSnapshot]:
    result = await db.execute(
        select(AnalyticsSnapshot)
        .where(AnalyticsSnapshot.publish_job_id == publish_job_id)
        .order_by(AnalyticsSnapshot.captured_at)
    )
    return list(result.scalars().all())


async def get_latest_snapshot(db: AsyncSession, publish_job_id: UUID) -> AnalyticsSnapshot | None:
    result = await db.execute(
        select(AnalyticsSnapshot)
        .where(AnalyticsSnapshot.publish_job_id == publish_job_id)
        .order_by(AnalyticsSnapshot.captured_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def record_snapshot(
    db: AsyncSession,
    publish_job_id: UUID,
    metrics: RawMetrics,
    *,
    captured_at: datetime | None = None,
) -> AnalyticsSnapshot:
    snapshot = AnalyticsSnapshot(
        publish_job_id=publish_job_id,
        reach=metrics.reach,
        watch_time_pct=metrics.watch_time_pct,
        retention_rate=metrics.retention_rate,
        shares=metrics.shares,
        comments=metrics.comments,
        ctr=metrics.ctr,
        new_followers=metrics.new_followers,
        captured_at=captured_at or datetime.now(UTC),
    )
    db.add(snapshot)
    await db.flush()
    await db.refresh(snapshot)
    return snapshot
