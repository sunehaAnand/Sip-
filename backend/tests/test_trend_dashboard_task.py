import asyncio
import uuid
from datetime import UTC, date, datetime

from sqlalchemy import select

from app.db.session import AsyncSessionLocal, engine
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.trend_score import TrendScore
from app.models.trend_score_history import TrendScoreHistory
from app.workers.trend_dashboard_task import generate_trend_dashboard_task

_TARGET_DATE = date(2026, 6, 1)  # arbitrary label for the snapshot row
_TOPIC = f"Task Test Topic {uuid.uuid4()}"


async def _seed() -> None:
    async with AsyncSessionLocal() as session:
        source = IntelligenceSource(
            name="Trend Task Test Source",
            type=SourceType.RSS,
            url="https://example.com/feed.xml",
            language="en",
            region="national",
            reliability_grade="A",
            active=True,
        )
        session.add(source)
        await session.flush()

        # Decay/archival in the task are relative to the real clock, not
        # _TARGET_DATE (which is just the snapshot row's label) — so the
        # score must be recent by wall-clock time to survive into the dashboard.
        published_at = datetime.now(UTC)
        item = ContentItem(
            source_id=source.id,
            external_id="trend-task-1",
            body="content",
            published_at=published_at,
            ingested_at=published_at,
        )
        session.add(item)
        await session.flush()

        tag = ContentTag(
            item_id=item.id,
            topic=_TOPIC,
            category="General",
            keywords=["a", "b", "c", "d", "e"],
            sentiment="neutral",
            target_audience="general",
            complexity="intermediate",
            evergreen_score=5,
            show_suitability_score=50,
        )
        session.add(tag)

        score = TrendScore(
            item_id=item.id,
            search_volume_score=70,
            x_engagement_score=70,
            news_frequency_score=70,
            public_impact_score=70,
            national_importance_score=70,
            composite_score=70,
            scored_at=published_at,
        )
        session.add(score)
        await session.commit()


async def _fetch_snapshot() -> TrendScoreHistory | None:
    async with AsyncSessionLocal() as session:
        return await session.scalar(
            select(TrendScoreHistory).where(TrendScoreHistory.snapshot_date == _TARGET_DATE)
        )


def test_task_generates_snapshot_for_explicit_date() -> None:
    # Plain sync test: exercises the real asyncio.run() path inside the Celery
    # task body, mirroring test_daily_report_task.py's pattern.
    asyncio.run(_seed())
    engine.sync_engine.pool.dispose()

    result = generate_trend_dashboard_task(_TARGET_DATE.isoformat())
    engine.sync_engine.pool.dispose()

    assert result == _TARGET_DATE.isoformat()

    snapshot = asyncio.run(_fetch_snapshot())
    engine.sync_engine.pool.dispose()

    assert snapshot is not None
    assert any(t["topic"] == _TOPIC for t in snapshot.top_topics)
