import asyncio
from datetime import date, datetime, timedelta

from app.db.session import AsyncSessionLocal
from app.services.daily_report import IST, generate_daily_report
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.daily_report_task.generate_daily_report_task")
def generate_daily_report_task(report_date_iso: str | None = None) -> str:
    """Celery beat entry point — fires daily at 7am IST, reporting on the prior IST day."""
    target_date = (
        date.fromisoformat(report_date_iso)
        if report_date_iso
        else datetime.now(IST).date() - timedelta(days=1)
    )
    asyncio.run(_run(target_date))
    return target_date.isoformat()


async def _run(target_date: date) -> None:
    async with AsyncSessionLocal() as session:
        await generate_daily_report(session, target_date)
        await session.commit()
