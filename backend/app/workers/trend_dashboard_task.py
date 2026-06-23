import asyncio
from datetime import date, datetime, timedelta

from app.db.session import AsyncSessionLocal
from app.services.daily_report import IST
from app.services.trend_dashboard import generate_daily_trend_dashboard
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.trend_dashboard_task.generate_trend_dashboard_task")
def generate_trend_dashboard_task(snapshot_date_iso: str | None = None) -> str:
    """Celery beat entry point — fires daily, reporting on the prior IST day."""
    target_date = (
        date.fromisoformat(snapshot_date_iso)
        if snapshot_date_iso
        else datetime.now(IST).date() - timedelta(days=1)
    )
    asyncio.run(_run(target_date))
    return target_date.isoformat()


async def _run(target_date: date) -> None:
    async with AsyncSessionLocal() as session:
        await generate_daily_trend_dashboard(session, target_date)
        await session.commit()
