import asyncio

from app.db.session import AsyncSessionLocal
from app.services.broadcast_gate_escalation import escalate_overdue_gates
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.broadcast_escalation_task.escalate_overdue_broadcast_gates_task")
def escalate_overdue_broadcast_gates_task() -> int:
    """Celery beat entry point — POL-SIP-049's 48h SLA check, run hourly."""
    return asyncio.run(_run())


async def _run() -> int:
    async with AsyncSessionLocal() as session:
        escalated = await escalate_overdue_gates(session)
        await session.commit()
        return len(escalated)
