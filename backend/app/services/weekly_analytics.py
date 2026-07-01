from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.show_brief import ShowBrief
from app.models.weekly_analytics_report import WeeklyAnalyticsReport

IST = ZoneInfo("Asia/Kolkata")

TOP_SHOWS_N = 5
TOP_TOPICS_N = 10
# "Underperformer" per CLAUDE.md §6 — deterministic, not AI: a show whose
# total reach this week is less than half the week's average across all
# shows that published that week. Not specified by CLAUDE.md; a
# reasonable, explainable default until real performance data says
# otherwise (same caveat as the SLA numbers in docs/POL-SIP-040).
UNDERPERFORMER_THRESHOLD = 0.5


async def get_weekly_report(db: AsyncSession, week_start: date) -> WeeklyAnalyticsReport | None:
    return await db.scalar(
        select(WeeklyAnalyticsReport).where(WeeklyAnalyticsReport.week_start_date == week_start)
    )


async def list_weekly_reports(db: AsyncSession) -> list[WeeklyAnalyticsReport]:
    result = await db.execute(
        select(WeeklyAnalyticsReport).order_by(WeeklyAnalyticsReport.week_start_date.desc())
    )
    return list(result.scalars().all())


async def _show_reach_for_week(
    db: AsyncSession, week_start: date
) -> list[tuple[ShowBrief, int]]:
    """Total reach per ShowBrief, using each PublishJob's latest
    AnalyticsSnapshot, for shows with at least one job published in
    [week_start, week_start + 7 days).
    """
    week_start_dt = datetime.combine(week_start, time.min, tzinfo=IST)
    week_end_dt = week_start_dt + timedelta(days=7)

    latest_captured_at = (
        select(
            AnalyticsSnapshot.publish_job_id,
            func.max(AnalyticsSnapshot.captured_at).label("max_captured_at"),
        )
        .group_by(AnalyticsSnapshot.publish_job_id)
        .subquery()
    )

    stmt = (
        select(ShowBrief, func.coalesce(func.sum(AnalyticsSnapshot.reach), 0))
        .join(PublishJob, PublishJob.show_brief_id == ShowBrief.id)
        .join(
            latest_captured_at,
            latest_captured_at.c.publish_job_id == PublishJob.id,
        )
        .join(
            AnalyticsSnapshot,
            (AnalyticsSnapshot.publish_job_id == latest_captured_at.c.publish_job_id)
            & (AnalyticsSnapshot.captured_at == latest_captured_at.c.max_captured_at),
        )
        .where(
            PublishJob.status == PublishJobStatus.PUBLISHED,
            PublishJob.published_at >= week_start_dt,
            PublishJob.published_at < week_end_dt,
        )
        .group_by(ShowBrief.id)
    )
    result = await db.execute(stmt)
    return [(show, reach) for show, reach in result.all()]


async def compute_top_shows(
    db: AsyncSession, week_start: date, *, n: int = TOP_SHOWS_N
) -> list[dict[str, object]]:
    shows_with_reach = await _show_reach_for_week(db, week_start)
    ranked = sorted(shows_with_reach, key=lambda pair: pair[1], reverse=True)[:n]
    return [
        {
            "show_brief_id": str(show.id),
            "title": show.title,
            "topic": show.topic,
            "total_reach": reach,
        }
        for show, reach in ranked
    ]


async def compute_top_topics(
    db: AsyncSession, week_start: date, *, n: int = TOP_TOPICS_N
) -> list[dict[str, object]]:
    shows_with_reach = await _show_reach_for_week(db, week_start)
    by_topic: dict[str, int] = {}
    for show, reach in shows_with_reach:
        by_topic[show.topic] = by_topic.get(show.topic, 0) + reach
    ranked = sorted(by_topic.items(), key=lambda pair: pair[1], reverse=True)[:n]
    return [{"topic": topic, "total_reach": reach} for topic, reach in ranked]


async def compute_underperformers(
    db: AsyncSession, week_start: date, *, threshold: float = UNDERPERFORMER_THRESHOLD
) -> list[dict[str, object]]:
    shows_with_reach = await _show_reach_for_week(db, week_start)
    if not shows_with_reach:
        return []

    average_reach = sum(reach for _, reach in shows_with_reach) / len(shows_with_reach)
    cutoff = average_reach * threshold

    return [
        {
            "show_brief_id": str(show.id),
            "title": show.title,
            "total_reach": reach,
            "average_reach": round(average_reach),
        }
        for show, reach in shows_with_reach
        if reach < cutoff
    ]


async def upsert_weekly_report(
    db: AsyncSession,
    week_start: date,
    *,
    top_shows: list[dict[str, object]],
    top_topics: list[dict[str, object]],
    underperformers: list[dict[str, object]],
) -> WeeklyAnalyticsReport:
    report = await db.scalar(
        select(WeeklyAnalyticsReport).where(
            WeeklyAnalyticsReport.week_start_date == week_start
        )
    )
    if report is None:
        report = WeeklyAnalyticsReport(week_start_date=week_start)
        db.add(report)

    report.top_shows = top_shows
    report.top_topics = top_topics
    report.underperformers = underperformers
    report.generated_at = datetime.now(UTC)

    await db.flush()
    await db.refresh(report)
    return report


async def generate_weekly_report(db: AsyncSession, week_start: date) -> WeeklyAnalyticsReport:
    top_shows = await compute_top_shows(db, week_start)
    top_topics = await compute_top_topics(db, week_start)
    underperformers = await compute_underperformers(db, week_start)
    return await upsert_weekly_report(
        db,
        week_start,
        top_shows=top_shows,
        top_topics=top_topics,
        underperformers=underperformers,
    )
