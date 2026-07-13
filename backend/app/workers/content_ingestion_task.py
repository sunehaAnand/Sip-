import asyncio
import logging
from typing import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal, engine
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services import intelligence_source as source_service
from app.services.news_api_adapter import run_news_api_ingest
from app.services.rss_adapter import run_rss_ingest
from app.services.x_adapter import run_x_ingest
from app.workers.celery_app import celery_app

logger = logging.getLogger("sip.scheduled_ingestion")

RunIngest = Callable[[AsyncSession, IntelligenceSource], Awaitable[int]]


async def _ingest_all_active(source_type: SourceType, run_ingest: RunIngest) -> dict[str, int]:
    """Fetch every active source of `source_type`, one fresh session per
    source (mirrors the manual /ingestion/{type}/{id} endpoint, which opens a
    new session per request). Reusing a single session across a commit() in
    a loop expires already-loaded ORM objects mid-iteration and triggers an
    unsafe implicit reload under SQLAlchemy's async engine — a fresh session
    per source sidesteps that entirely, and also means one bad source can't
    taint another's transaction."""
    async with AsyncSessionLocal() as list_session:
        sources = await source_service.list_sources(list_session, active_only=True)
    source_ids = [s.id for s in sources if s.type is source_type]

    results: dict[str, int] = {}
    for source_id in source_ids:
        async with AsyncSessionLocal() as session:
            try:
                source = await source_service.get_source(session, source_id)
                if source is None:
                    continue
                results[str(source_id)] = await run_ingest(session, source)
                await session.commit()
            except Exception:
                logger.exception(
                    "Scheduled ingestion failed for source %s (%s)", source_id, source_type.value,
                )
                await session.rollback()
                results[str(source_id)] = -1
    return results


def _run_and_dispose(source_type: SourceType, run_ingest: RunIngest) -> dict[str, int]:
    """Every task below wraps its `asyncio.run(...)` call in this instead of
    calling it directly. The Celery worker process is long-lived and reuses
    one child process across many task invocations, but `asyncio.run()`
    tears down its event loop when the task body returns. The async engine's
    connection pool (`app.db.session.engine`) doesn't know that — if it's
    still holding a pooled asyncpg connection from *this* run's loop, the
    *next* scheduled run (RSS again in 2h, or NewsAPI/X landing on the same
    worker child in between) reuses it under a new loop and asyncpg/greenlet
    breaks (MissingGreenlet, or "Future attached to a different loop").
    Disposing the pool after every run forces the next one to open fresh
    connections under its own loop — the same fix the test suite already
    applies between calls (see test_trend_dashboard_task.py)."""
    try:
        return asyncio.run(_ingest_all_active(source_type, run_ingest))
    finally:
        engine.sync_engine.pool.dispose()


@celery_app.task(name="app.workers.content_ingestion_task.ingest_all_rss_task")
def ingest_all_rss_task() -> dict[str, int]:
    """Celery beat entry point — every 2h, fetches every active RSS source."""
    return _run_and_dispose(SourceType.RSS, run_rss_ingest)


@celery_app.task(name="app.workers.content_ingestion_task.ingest_all_news_api_task")
def ingest_all_news_api_task() -> dict[str, int]:
    """Celery beat entry point — every 2h, fetches every active NewsAPI source."""
    return _run_and_dispose(SourceType.NEWS_API, run_news_api_ingest)


@celery_app.task(name="app.workers.content_ingestion_task.ingest_all_x_task")
def ingest_all_x_task() -> dict[str, int]:
    """Celery beat entry point — every 15min, fetches every active X source.

    Requires SIP_X_API_BEARER_TOKEN to be set; until then every source in the
    run fails individually (logged, -1 in the result dict) and is retried on
    the next tick rather than blocking RSS/NewsAPI ingestion."""
    return _run_and_dispose(SourceType.X, run_x_ingest)
