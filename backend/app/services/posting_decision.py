from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.posting_decision import PostingDecision, PostingDecisionStatus
from app.models.show_brief import ShowBrief
from app.schemas.posting_decision import PostingDecisionCreate

_REVIEWABLE_STATUSES = (PostingDecisionStatus.PENDING_OVERRIDE,)


class PostingDecisionNotReviewableError(Exception):
    pass


async def get_posting_decision(db: AsyncSession, decision_id: UUID) -> PostingDecision | None:
    return await db.get(PostingDecision, decision_id)


async def list_posting_decisions_for_brief(
    db: AsyncSession, show_brief_id: UUID
) -> list[PostingDecision]:
    result = await db.execute(
        select(PostingDecision)
        .where(PostingDecision.show_brief_id == show_brief_id)
        .order_by(PostingDecision.created_at)
    )
    return list(result.scalars().all())


async def create_posting_decision(
    db: AsyncSession, show_brief: ShowBrief, payload: PostingDecisionCreate, *, decided_by: str
) -> PostingDecision:
    """A non-override decision is APPROVED immediately — distribution_lead's
    own judgment is sufficient for the standard path. An override starts
    PENDING_OVERRIDE and needs a separate approver (see review_override).
    """
    status = (
        PostingDecisionStatus.PENDING_OVERRIDE
        if payload.is_override
        else PostingDecisionStatus.APPROVED
    )
    decision = PostingDecision(
        show_brief_id=show_brief.id,
        decided_by=decided_by,
        status=status,
        **payload.model_dump(),
    )
    db.add(decision)
    await db.flush()
    await db.refresh(decision)
    return decision


async def _get_reviewable_decision(decision: PostingDecision) -> PostingDecision:
    if decision.status not in _REVIEWABLE_STATUSES:
        raise PostingDecisionNotReviewableError(
            f"Posting decision {decision.id} is {decision.status.value}, "
            "not awaiting override review"
        )
    return decision


async def approve_override(
    db: AsyncSession, decision: PostingDecision, *, actor_sub: str
) -> PostingDecision:
    await _get_reviewable_decision(decision)
    decision.status = PostingDecisionStatus.OVERRIDE_APPROVED
    decision.override_reviewed_by = actor_sub
    decision.override_reviewed_at = datetime.now(UTC)
    await db.flush()
    await db.refresh(decision)
    return decision


async def reject_override(
    db: AsyncSession, decision: PostingDecision, *, actor_sub: str
) -> PostingDecision:
    await _get_reviewable_decision(decision)
    decision.status = PostingDecisionStatus.OVERRIDE_REJECTED
    decision.override_reviewed_by = actor_sub
    decision.override_reviewed_at = datetime.now(UTC)
    await db.flush()
    await db.refresh(decision)
    return decision
