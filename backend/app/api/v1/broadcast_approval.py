from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.models.broadcast_approval import BroadcastGate
from app.schemas.broadcast_approval import BroadcastApprovalActionRequest, BroadcastApprovalRead
from app.services import broadcast_approval as service
from app.services import show_brief as show_brief_service

router = APIRouter(
    prefix="/show-briefs/{brief_id}/broadcast-approvals", tags=["broadcast-approval"]
)

# Starting the workflow is owned by whoever hands the show off from M09 to
# M10 — production_manager (M07-M09) or executive_producer (M06-M10
# oversight). legal_team only needs read access plus their own gate.
_can_start = require_roles("production_manager", "executive_producer")
_can_read = require_roles("production_manager", "executive_producer", "legal_team")

_GATE_ROLES: dict[BroadcastGate, str] = {
    BroadcastGate.LEGAL: "legal_team",
    # CLAUDE.md's role table has no separate "management" role for M10 either
    # (same gap as M06's editorial/management split) — executive_producer's
    # documented scope already spans broadcast sign-off.
    BroadcastGate.EDITORIAL: "executive_producer",
    BroadcastGate.MANAGEMENT: "executive_producer",
}


def _require_gate_role(user: KeycloakUser, gate: BroadcastGate) -> None:
    required_role = _GATE_ROLES[gate]
    if "platform_admin" in user.roles or required_role in user.roles:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"The {gate.value} gate requires the {required_role} role",
    )


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


@router.post("", response_model=list[BroadcastApprovalRead], status_code=status.HTTP_201_CREATED)
async def start_broadcast_approval(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_start),
) -> list[BroadcastApprovalRead]:
    brief = await _get_brief_or_404(db, brief_id)

    try:
        gates = await service.start_broadcast_approval_workflow(db, brief)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    results = [BroadcastApprovalRead.model_validate(g) for g in gates]
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="broadcast_approval.started",
        entity_type="ShowBrief",
        entity_id=brief.id,
        after={"gates": [r.model_dump(mode="json") for r in results]},
    )
    return results


@router.get("", response_model=list[BroadcastApprovalRead])
async def list_broadcast_approvals(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[BroadcastApprovalRead]:
    await _get_brief_or_404(db, brief_id)
    gates = await service.get_gates(db, brief_id)
    return [BroadcastApprovalRead.model_validate(g) for g in gates]


@router.post("/{gate}/clear", response_model=BroadcastApprovalRead)
async def clear_broadcast_gate(
    brief_id: UUID,
    gate: BroadcastGate,
    payload: BroadcastApprovalActionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_read),
) -> BroadcastApprovalRead:
    _require_gate_role(current_user, gate)
    brief = await _get_brief_or_404(db, brief_id)

    try:
        approval = await service.clear_gate(
            db,
            brief,
            gate,
            actor_sub=current_user.sub,
            checklist_snapshot=payload.checklist_snapshot,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = BroadcastApprovalRead.model_validate(approval)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action=f"broadcast_approval.{gate.value}_cleared",
        entity_type="BroadcastApproval",
        entity_id=approval.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.post("/{gate}/reject", response_model=BroadcastApprovalRead)
async def reject_broadcast_gate(
    brief_id: UUID,
    gate: BroadcastGate,
    payload: BroadcastApprovalActionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_read),
) -> BroadcastApprovalRead:
    _require_gate_role(current_user, gate)
    brief = await _get_brief_or_404(db, brief_id)

    try:
        approval = await service.reject_gate(
            db,
            brief,
            gate,
            actor_sub=current_user.sub,
            checklist_snapshot=payload.checklist_snapshot,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = BroadcastApprovalRead.model_validate(approval)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action=f"broadcast_approval.{gate.value}_rejected",
        entity_type="BroadcastApproval",
        entity_id=approval.id,
        after=result.model_dump(mode="json"),
    )
    return result
