from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broadcast_approval import BroadcastApproval, BroadcastApprovalStatus, BroadcastGate
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.services import broadcast_gate_notifications

GATE_ORDER = [BroadcastGate.LEGAL, BroadcastGate.EDITORIAL, BroadcastGate.MANAGEMENT]


async def get_gate(
    db: AsyncSession, show_brief_id: UUID, gate: BroadcastGate
) -> BroadcastApproval | None:
    return await db.scalar(
        select(BroadcastApproval).where(
            BroadcastApproval.show_brief_id == show_brief_id, BroadcastApproval.gate == gate
        )
    )


async def get_gates(db: AsyncSession, show_brief_id: UUID) -> list[BroadcastApproval]:
    result = await db.execute(
        select(BroadcastApproval).where(BroadcastApproval.show_brief_id == show_brief_id)
    )
    by_gate = {g.gate: g for g in result.scalars().all()}
    return [by_gate[gate] for gate in GATE_ORDER if gate in by_gate]


async def start_broadcast_approval_workflow(
    db: AsyncSession, show_brief: ShowBrief
) -> list[BroadcastApproval]:
    """Create all 3 PENDING gates.

    Unlike ShowApproval (M06), this doesn't flip ShowBrief.status — there's
    no "broadcast_cleared"/"broadcast_rejected" state modeled on ShowBrief,
    so the gates are self-contained, the same gap GoNoGoCheck and
    QCChecklist already live with. Requires the brief to have cleared M06
    (status == approved); a brief still in draft, pending_approval, or
    rejected has no business entering M10.
    """
    if show_brief.status is not ShowBriefStatus.APPROVED:
        raise ValueError(
            f"ShowBrief {show_brief.id} cannot start broadcast approval: status is "
            f"{show_brief.status.value}, only an approved brief can enter M10"
        )

    existing = await get_gates(db, show_brief.id)
    if existing:
        raise ValueError(f"ShowBrief {show_brief.id} already has a broadcast approval workflow")

    gates = [BroadcastApproval(show_brief_id=show_brief.id, gate=gate) for gate in GATE_ORDER]
    for gate_row in gates:
        db.add(gate_row)

    await db.flush()
    for gate_row in gates:
        await db.refresh(gate_row)

    await broadcast_gate_notifications.notify_gate_submitted(show_brief, GATE_ORDER[0])
    return gates


async def _assert_prior_gates_cleared(
    db: AsyncSession, show_brief_id: UUID, gate: BroadcastGate
) -> None:
    idx = GATE_ORDER.index(gate)
    for prior_gate in GATE_ORDER[:idx]:
        prior = await get_gate(db, show_brief_id, prior_gate)
        if prior is None or prior.status is not BroadcastApprovalStatus.CLEARED:
            raise ValueError(
                f"Cannot act on the {gate.value} gate before the {prior_gate.value} "
                "gate is cleared"
            )


async def _get_actionable_gate(
    db: AsyncSession, show_brief: ShowBrief, gate: BroadcastGate
) -> BroadcastApproval:
    approval = await get_gate(db, show_brief.id, gate)
    if approval is None:
        raise ValueError(f"ShowBrief {show_brief.id} has no {gate.value} broadcast gate")
    if approval.status is not BroadcastApprovalStatus.PENDING:
        raise ValueError(
            f"{gate.value} gate is already {approval.status.value}, cannot act on it again"
        )
    await _assert_prior_gates_cleared(db, show_brief.id, gate)
    return approval


async def clear_gate(
    db: AsyncSession,
    show_brief: ShowBrief,
    gate: BroadcastGate,
    *,
    actor_sub: str,
    checklist_snapshot: dict[str, Any] | None = None,
) -> BroadcastApproval:
    approval = await _get_actionable_gate(db, show_brief, gate)

    approval.status = BroadcastApprovalStatus.CLEARED
    approval.cleared_by = actor_sub
    approval.cleared_at = datetime.now(UTC)
    approval.checklist_snapshot = checklist_snapshot

    await db.flush()
    await db.refresh(approval)

    is_final_gate = gate is GATE_ORDER[-1]
    next_gate = None if is_final_gate else GATE_ORDER[GATE_ORDER.index(gate) + 1]
    await broadcast_gate_notifications.notify_gate_cleared(show_brief, gate, next_gate)
    return approval


async def reject_gate(
    db: AsyncSession,
    show_brief: ShowBrief,
    gate: BroadcastGate,
    *,
    actor_sub: str,
    checklist_snapshot: dict[str, Any] | None = None,
) -> BroadcastApproval:
    """Rejecting a gate halts the sequence for the gates after it: any
    later gate's _assert_prior_gates_cleared check fails the moment a prior
    gate isn't CLEARED — REJECTED included — so no separate "halted" flag
    is needed.
    """
    approval = await _get_actionable_gate(db, show_brief, gate)

    approval.status = BroadcastApprovalStatus.REJECTED
    approval.cleared_by = actor_sub
    approval.cleared_at = datetime.now(UTC)
    approval.checklist_snapshot = checklist_snapshot

    await db.flush()
    await db.refresh(approval)

    await broadcast_gate_notifications.notify_gate_rejected(show_brief, gate)
    return approval
