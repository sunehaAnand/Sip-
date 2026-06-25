import asyncio
import logging

from app.db.session import AsyncSessionLocal, engine
from app.integrations import analytics_clients, credential_vault
from app.integrations.analytics_clients import AnalyticsClientError
from app.services import analytics_ingestion
from app.workers.celery_app import celery_app

logger = logging.getLogger("sip.analytics_ingestion")


@celery_app.task(name="app.workers.analytics_ingestion_task.ingest_analytics_task")
def ingest_analytics_task() -> int:
    """Celery beat entry point — polls every PUBLISHED job (within the
    freshness window) on a supported platform and records a new
    AnalyticsSnapshot. One job's poller failing (a single platform outage,
    a stale credential) must not block ingestion for every other job, so
    failures are logged and skipped, not raised.

    Disposes the engine's pool from inside the same loop the connections
    were opened on before returning — POL-SIP-051 found the sync
    `engine.sync_engine.pool.dispose()` pattern (used in tests/conftest.py)
    can't actually close an async connection, which leaves loop-bound
    connections behind for pool_pre_ping to choke on the next time this
    worker process calls asyncio.run() again (a later beat tick, or any
    other task in the same process).
    """

    async def _run_and_dispose() -> int:
        try:
            return await _run()
        finally:
            await engine.dispose()

    return asyncio.run(_run_and_dispose())


async def _run() -> int:
    async with AsyncSessionLocal() as session:
        due = await analytics_ingestion.find_jobs_needing_snapshot(session)
        recorded = 0
        for job, target in due:
            try:
                credential = await credential_vault.resolve_credential(
                    target.credential_vault_ref
                )
                assert job.external_ref is not None  # PUBLISHED jobs always have one
                metrics = await analytics_clients.fetch_metrics(
                    target.platform, external_ref=job.external_ref, credential=credential
                )
                await analytics_ingestion.record_snapshot(session, job.id, metrics)
                recorded += 1
            except AnalyticsClientError:
                logger.exception(
                    "Analytics poll failed for publish job %s on platform %s",
                    job.id,
                    target.platform.value,
                )
        await session.commit()
        return recorded
