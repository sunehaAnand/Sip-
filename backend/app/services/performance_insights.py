from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.f6_ai import ai_call
from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.show_brief import ShowBrief
from app.schemas.performance_insights import PerformanceInsightsResponse
from app.services.ai_confidence import require_confidence

IST = ZoneInfo("Asia/Kolkata")
PROMPT_ID = "sip.perf_insights_v1"


class NoPerformanceDataError(Exception):
    pass


async def get_show_weekly_metrics(
    db: AsyncSession, show_brief_id: UUID, week_start: date
) -> dict[str, float] | None:
    """Aggregates each of this show's PublishJobs' *latest* AnalyticsSnapshot
    (POL-SIP-056) — same "latest per job, this week's published jobs only"
    shape as weekly_analytics.py's dashboard query (POL-SIP-057), scoped to
    one show instead of every show that week. Returns None if this show
    has no measured, published job in that week at all.
    """
    week_start_dt = datetime.combine(week_start, time.min, tzinfo=IST)
    week_end_dt = week_start_dt + timedelta(days=7)

    exists_stmt = (
        select(PublishJob.id)
        .where(
            PublishJob.show_brief_id == show_brief_id,
            PublishJob.status == PublishJobStatus.PUBLISHED,
            PublishJob.published_at >= week_start_dt,
            PublishJob.published_at < week_end_dt,
        )
        .limit(1)
    )
    if (await db.execute(exists_stmt)).first() is None:
        return None

    latest_captured_at = (
        select(
            AnalyticsSnapshot.publish_job_id,
            func.max(AnalyticsSnapshot.captured_at).label("max_captured_at"),
        )
        .group_by(AnalyticsSnapshot.publish_job_id)
        .subquery()
    )

    stmt = (
        select(
            func.coalesce(func.sum(AnalyticsSnapshot.reach), 0),
            func.coalesce(func.avg(AnalyticsSnapshot.watch_time_pct), 0),
            func.coalesce(func.avg(AnalyticsSnapshot.retention_rate), 0),
            func.coalesce(func.sum(AnalyticsSnapshot.shares), 0),
            func.coalesce(func.sum(AnalyticsSnapshot.comments), 0),
            func.coalesce(func.avg(AnalyticsSnapshot.ctr), 0),
            func.coalesce(func.sum(AnalyticsSnapshot.new_followers), 0),
        )
        .join(PublishJob, PublishJob.id == AnalyticsSnapshot.publish_job_id)
        .join(
            latest_captured_at,
            (latest_captured_at.c.publish_job_id == AnalyticsSnapshot.publish_job_id)
            & (latest_captured_at.c.max_captured_at == AnalyticsSnapshot.captured_at),
        )
        .where(
            PublishJob.show_brief_id == show_brief_id,
            PublishJob.status == PublishJobStatus.PUBLISHED,
            PublishJob.published_at >= week_start_dt,
            PublishJob.published_at < week_end_dt,
        )
    )
    reach, watch_time_pct, retention_rate, shares, comments, ctr, new_followers = (
        await db.execute(stmt)
    ).one()
    return {
        "reach": int(reach),
        "watch_time_pct": float(watch_time_pct),
        "retention_rate": float(retention_rate),
        "shares": int(shares),
        "comments": int(comments),
        "ctr": float(ctr),
        "new_followers": int(new_followers),
    }


async def generate_performance_insights(
    db: AsyncSession,
    show_brief: ShowBrief,
    week_start: date,
    *,
    correlation_id: str | None = None,
) -> PerformanceInsightsResponse:
    """Ephemeral, like format_select_v1/guest_recommend_v1 — not persisted;
    this is generated on demand for the weekly review meeting, not a new
    entity CLAUDE.md asks for.
    """
    metrics = await get_show_weekly_metrics(db, show_brief.id, week_start)
    if metrics is None:
        raise NoPerformanceDataError(
            f"ShowBrief {show_brief.id} has no published, measured performance "
            f"for the week of {week_start.isoformat()}"
        )

    output = await ai_call(
        prompt_id=PROMPT_ID,
        inputs={
            "title": show_brief.title,
            "topic": show_brief.topic,
            **metrics,
        },
        correlation_id=correlation_id,
    )

    require_confidence(output["confidence"], context=PROMPT_ID)
    return PerformanceInsightsResponse(
        narrative=output["narrative"],
        recommendations=output["recommendations"],
        confidence=output["confidence"],
    )
