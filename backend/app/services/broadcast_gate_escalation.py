from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.broadcast_approval import BroadcastApproval, BroadcastApprovalStatus
from app.services import broadcast_approval as approval_service
from app.services import broadcast_gate_notifications
from app.services import show_brief as show_brief_service


def find_bottleneck_gate(
    gates: list[BroadcastApproval],
) -> tuple[BroadcastApproval, datetime] | None:
    """The single gate currently blocking the pipeline, and the timestamp
    it's been waiting since.

    All 3 gate rows are created together (same created_at), but a gate only
    becomes *actionable* once every gate before it is CLEARED — so "waiting
    since" for the first PENDING gate is either the prior gate's cleared_at,
    or this gate's own created_at if it's first in GATE_ORDER. A REJECTED
    gate halts the sequence entirely (POL-SIP-048): nothing after it is
    actionable, so there's no bottleneck left to escalate.
    """
    waiting_since = None
    for gate in gates:
        if gate.status is BroadcastApprovalStatus.CLEARED:
            waiting_since = gate.cleared_at
            continue
        if gate.status is BroadcastApprovalStatus.REJECTED:
            return None
        return gate, (waiting_since if waiting_since is not None else gate.created_at)
    return None


async def _show_brief_ids_with_pending_gates(db: AsyncSession) -> list[UUID]:
    result = await db.execute(
        select(BroadcastApproval.show_brief_id)
        .where(BroadcastApproval.status == BroadcastApprovalStatus.PENDING)
        .distinct()
    )
    return list(result.scalars().all())


async def escalate_overdue_gates(
    db: AsyncSession,
    *,
    now: datetime | None = None,
    threshold_hours: int | None = None,
) -> list[BroadcastApproval]:
    """POL-SIP-049 SLA check: find each show's actionable bottleneck gate
    and escalate it once it's been waiting past the threshold.

    Idempotent per gate via escalated_at — a gate that's already been
    flagged doesn't fire another notification on every periodic run.
    """
    now = now or datetime.now(UTC)
    threshold = timedelta(hours=threshold_hours or settings.broadcast_gate_escalation_hours)

    escalated: list[BroadcastApproval] = []
    for show_brief_id in await _show_brief_ids_with_pending_gates(db):
        gates = await approval_service.get_gates(db, show_brief_id)
        bottleneck = find_bottleneck_gate(gates)
        if bottleneck is None:
            continue

        gate, waiting_since = bottleneck
        if gate.escalated_at is not None:
            continue
        if now - waiting_since < threshold:
            continue

        gate.escalated_at = now
        show_brief = await show_brief_service.get_show_brief(db, show_brief_id)
        assert show_brief is not None  # FK guarantees the brief still exists
        hours_pending = int((now - waiting_since).total_seconds() // 3600)
        await broadcast_gate_notifications.notify_gate_escalated(
            show_brief, gate.gate, hours_pending
        )
        escalated.append(gate)

    if escalated:
        await db.flush()
    return escalated
