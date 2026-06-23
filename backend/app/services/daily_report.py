from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.daily_intelligence_report import DailyIntelligenceReport

IST = ZoneInfo("Asia/Kolkata")

DEFAULT_TOP_N = 10


async def compute_top_topics(
    db: AsyncSession,
    report_date: date,
    *,
    n: int = DEFAULT_TOP_N,
    source_id: UUID | None = None,
) -> list[dict[str, object]]:
    """Rank ContentTag topics by frequency among items published that IST day."""
    day_start = datetime.combine(report_date, time.min, tzinfo=IST)
    day_end = day_start + timedelta(days=1)

    stmt = (
        select(ContentTag.topic, func.count().label("topic_count"))
        .join(ContentItem, ContentItem.id == ContentTag.item_id)
        .where(ContentItem.published_at >= day_start, ContentItem.published_at < day_end)
        .group_by(ContentTag.topic)
        .order_by(func.count().desc())
        .limit(n)
    )
    if source_id is not None:
        stmt = stmt.where(ContentItem.source_id == source_id)

    result = await db.execute(stmt)
    return [{"topic": topic, "count": count} for topic, count in result.all()]


async def upsert_daily_report(
    db: AsyncSession, report_date: date, top_topics: list[dict[str, object]]
) -> DailyIntelligenceReport:
    report = await db.scalar(
        select(DailyIntelligenceReport).where(
            DailyIntelligenceReport.report_date == report_date
        )
    )
    if report is None:
        report = DailyIntelligenceReport(report_date=report_date)
        db.add(report)

    report.top_topics = top_topics
    report.generated_at = datetime.now(UTC)

    await db.flush()
    await db.refresh(report)
    return report


async def generate_daily_report(
    db: AsyncSession, report_date: date, *, n: int = DEFAULT_TOP_N
) -> DailyIntelligenceReport:
    top_topics = await compute_top_topics(db, report_date, n=n)
    return await upsert_daily_report(db, report_date, top_topics)
