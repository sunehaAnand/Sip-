import asyncio
from datetime import date, datetime

from sqlalchemy import select

from app.db.session import AsyncSessionLocal, engine
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.daily_intelligence_report import DailyIntelligenceReport
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services.daily_report import IST
from app.workers.daily_report_task import generate_daily_report_task

_TARGET_DATE = date(2026, 3, 1)


async def _seed() -> None:
    async with AsyncSessionLocal() as session:
        source = IntelligenceSource(
            name="Task Test Source",
            type=SourceType.RSS,
            url="https://example.com/feed.xml",
            language="en",
            region="national",
            reliability_grade="A",
            active=True,
        )
        session.add(source)
        await session.flush()

        published_at = datetime(
            _TARGET_DATE.year, _TARGET_DATE.month, _TARGET_DATE.day, 9, tzinfo=IST
        )
        item = ContentItem(
            source_id=source.id,
            external_id="task-test-1",
            body="content about Energy",
            published_at=published_at,
            ingested_at=published_at,
        )
        session.add(item)
        await session.flush()

        tag = ContentTag(
            item_id=item.id,
            topic="Energy",
            category="General",
            keywords=["a", "b", "c", "d", "e"],
            sentiment="neutral",
            target_audience="general",
            complexity="intermediate",
            evergreen_score=5,
            show_suitability_score=50,
        )
        session.add(tag)
        await session.commit()


async def _fetch_report() -> DailyIntelligenceReport | None:
    async with AsyncSessionLocal() as session:
        return await session.scalar(
            select(DailyIntelligenceReport).where(
                DailyIntelligenceReport.report_date == _TARGET_DATE
            )
        )


def test_task_generates_report_for_explicit_date() -> None:
    # Plain sync test: exercises the real asyncio.run() path inside the Celery
    # task body, which cannot run from inside an already-running event loop
    # (i.e. cannot be called from an async test).
    asyncio.run(_seed())
    engine.sync_engine.pool.dispose()

    result = generate_daily_report_task(_TARGET_DATE.isoformat())
    engine.sync_engine.pool.dispose()

    assert result == _TARGET_DATE.isoformat()

    report = asyncio.run(_fetch_report())
    engine.sync_engine.pool.dispose()

    # generate_daily_report aggregates platform-wide (no source scoping, by
    # design — it's the whole-platform daily report), so don't assert an
    # exact count: just that the topic this run seeded is present and ranked.
    assert report is not None
    assert report.top_topics[0]["topic"] == "Energy"
    assert report.top_topics[0]["count"] >= 1
