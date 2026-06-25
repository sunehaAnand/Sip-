from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.posting_decision import PostingDecisionCreate, PostingDecisionRead
from app.services import posting_decision as service
from app.services import publish_target as publish_target_service
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/posting-decisions", tags=["posting-decisions"])

# distribution_lead owns M11-M12 per CLAUDE.md's role table and makes the
# decision; override review goes to executive_producer instead — the same
# separation of duties already applied to EditVersion sign-off
# (POL-SIP-043): the person making the call shouldn't also be the one who
# waves through their own deviation from the standard path.
_can_decide = require_roles("distribution_lead")
_can_review_override = require_roles("executive_producer")
_can_read = require_roles("distribution_lead", "executive_producer")


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


async def _get_decision_or_404(db: AsyncSession, brief_id: UUID, decision_id: UUID):
    decision = await service.get_posting_decision(db, decision_id)
    if decision is None or decision.show_brief_id != brief_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Posting decision not found"
        )
    return decision


@router.post("", response_model=PostingDecisionRead, status_code=status.HTTP_201_CREATED)
async def create_posting_decision(
    brief_id: UUID,
    payload: PostingDecisionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_decide),
) -> PostingDecisionRead:
    brief = await _get_brief_or_404(db, brief_id)
    target = await publish_target_service.get_publish_target(db, payload.publish_target_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Publish target not found"
        )

    decision = await service.create_posting_decision(
        db, brief, payload, decided_by=current_user.sub
    )

    result = PostingDecisionRead.model_validate(decision)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="posting_decision.created",
        entity_type="PostingDecision",
        entity_id=decision.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[PostingDecisionRead])
async def list_posting_decisions(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[PostingDecisionRead]:
    await _get_brief_or_404(db, brief_id)
    decisions = await service.list_posting_decisions_for_brief(db, brief_id)
    return [PostingDecisionRead.model_validate(d) for d in decisions]


@router.get("/{decision_id}", response_model=PostingDecisionRead)
async def get_posting_decision(
    brief_id: UUID,
    decision_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> PostingDecisionRead:
    await _get_brief_or_404(db, brief_id)
    decision = await _get_decision_or_404(db, brief_id, decision_id)
    return PostingDecisionRead.model_validate(decision)


@router.post("/{decision_id}/override/approve", response_model=PostingDecisionRead)
async def approve_override(
    brief_id: UUID,
    decision_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_review_override),
) -> PostingDecisionRead:
    await _get_brief_or_404(db, brief_id)
    decision = await _get_decision_or_404(db, brief_id, decision_id)
    before = PostingDecisionRead.model_validate(decision).model_dump(mode="json")

    try:
        updated = await service.approve_override(db, decision, actor_sub=current_user.sub)
    except service.PostingDecisionNotReviewableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = PostingDecisionRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="posting_decision.override_approved",
        entity_type="PostingDecision",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.post("/{decision_id}/override/reject", response_model=PostingDecisionRead)
async def reject_override(
    brief_id: UUID,
    decision_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_review_override),
) -> PostingDecisionRead:
    await _get_brief_or_404(db, brief_id)
    decision = await _get_decision_or_404(db, brief_id, decision_id)
    before = PostingDecisionRead.model_validate(decision).model_dump(mode="json")

    try:
        updated = await service.reject_override(db, decision, actor_sub=current_user.sub)
    except service.PostingDecisionNotReviewableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = PostingDecisionRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="posting_decision.override_rejected",
        entity_type="PostingDecision",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result
