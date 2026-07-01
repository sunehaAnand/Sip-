import asyncio
from datetime import date, datetime, timedelta

from app.db.session import AsyncSessionLocal, engine
from app.services.weekly_analytics import IST, generate_weekly_report
from app.services.weekly_analytics_notifications import notify_weekly_report
from app.workers.celery_app import celery_app


def _previous_week_start(today: date) -> date:
    this_week_monday = today - timedelta(days=today.weekday())
    return this_week_monday - timedelta(days=7)


@celery_app.task(name="app.workers.weekly_analytics_task.generate_weekly_analytics_report_task")
def generate_weekly_analytics_report_task(week_start_iso: str | None = None) -> str:
    """Celery beat entry point — fires weekly, reporting on the
    just-completed Monday-Sunday IST week.

    Disposes the engine's pool from inside the same loop the connections
    were opened on before returning — see POL-SIP-051/056's notes on why
    the sync `engine.sync_engine.pool.dispose()` pattern (used in
    tests/conftest.py) can't actually close an async connection, and
    leaves loop-bound connections behind for pool_pre_ping to choke on
    the next time this worker process calls asyncio.run() again.
    """
    week_start = (
        date.fromisoformat(week_start_iso)
        if week_start_iso
        else _previous_week_start(datetime.now(IST).date())
    )

    async def _run_and_dispose() -> None:
        try:
            await _run(week_start)
        finally:
            await engine.dispose()

    asyncio.run(_run_and_dispose())
    return week_start.isoformat()


async def _run(week_start: date) -> None:
    async with AsyncSessionLocal() as session:
        report = await generate_weekly_report(session, week_start)
        await session.commit()
        await notify_weekly_report(week_start, report)
