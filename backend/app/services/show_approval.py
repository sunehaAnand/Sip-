from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.show_approval import ApprovalStage, ApprovalStatus, ShowApproval
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.services import approval_notifications

STAGE_ORDER = [ApprovalStage.CONTENT, ApprovalStage.EDITORIAL, ApprovalStage.MANAGEMENT]


async def get_approval(
    db: AsyncSession, show_brief_id: UUID, stage: ApprovalStage
) -> ShowApproval | None:
    return await db.scalar(
        select(ShowApproval).where(
            ShowApproval.show_brief_id == show_brief_id, ShowApproval.stage == stage
        )
    )


async def get_approvals(db: AsyncSession, show_brief_id: UUID) -> list[ShowApproval]:
    result = await db.execute(
        select(ShowApproval).where(ShowApproval.show_brief_id == show_brief_id)
    )
    by_stage = {a.stage: a for a in result.scalars().all()}
    return [by_stage[stage] for stage in STAGE_ORDER if stage in by_stage]


async def start_approval_workflow(db: AsyncSession, show_brief: ShowBrief) -> list[ShowApproval]:
    """Create all 3 PENDING stages and move the brief to pending_approval.

    All 3 rows are created together, up front — there is no "stage 2 doesn't
    exist yet" state, only "stage 2 is pending until stage 1 is approved".
    """
    if show_brief.status is not ShowBriefStatus.DRAFT:
        raise ValueError(
            f"ShowBrief {show_brief.id} cannot be submitted: status is "
            f"{show_brief.status.value}, only draft briefs can be submitted"
        )

    approvals = [ShowApproval(show_brief_id=show_brief.id, stage=stage) for stage in STAGE_ORDER]
    for approval in approvals:
        db.add(approval)
    show_brief.status = ShowBriefStatus.PENDING_APPROVAL

    await db.flush()
    for approval in approvals:
        await db.refresh(approval)

    await approval_notifications.notify_stage_submitted(show_brief, STAGE_ORDER[0])
    return approvals


async def _assert_prior_stages_approved(
    db: AsyncSession, show_brief_id: UUID, stage: ApprovalStage
) -> None:
    idx = STAGE_ORDER.index(stage)
    for prior_stage in STAGE_ORDER[:idx]:
        prior = await get_approval(db, show_brief_id, prior_stage)
        if prior is None or prior.status is not ApprovalStatus.APPROVED:
            raise ValueError(
                f"Cannot act on the {stage.value} stage before the {prior_stage.value} "
                "stage is approved"
            )


async def _get_actionable_approval(
    db: AsyncSession, show_brief: ShowBrief, stage: ApprovalStage
) -> ShowApproval:
    approval = await get_approval(db, show_brief.id, stage)
    if approval is None:
        raise ValueError(f"ShowBrief {show_brief.id} has no {stage.value} approval stage")
    if approval.status is not ApprovalStatus.PENDING:
        raise ValueError(
            f"{stage.value} stage is already {approval.status.value}, cannot act on it again"
        )
    await _assert_prior_stages_approved(db, show_brief.id, stage)
    return approval


async def approve_stage(
    db: AsyncSession,
    show_brief: ShowBrief,
    stage: ApprovalStage,
    *,
    actor_sub: str,
    checklist_snapshot: dict[str, Any] | None = None,
) -> ShowApproval:
    approval = await _get_actionable_approval(db, show_brief, stage)

    approval.status = ApprovalStatus.APPROVED
    approval.approved_by = actor_sub
    approval.approved_at = datetime.now(UTC)
    approval.checklist_snapshot = checklist_snapshot

    is_final_stage = stage is STAGE_ORDER[-1]
    if is_final_stage:
        show_brief.status = ShowBriefStatus.APPROVED

    await db.flush()
    await db.refresh(approval)

    next_stage = None if is_final_stage else STAGE_ORDER[STAGE_ORDER.index(stage) + 1]
    await approval_notifications.notify_stage_approved(show_brief, stage, next_stage)
    return approval


async def reject_stage(
    db: AsyncSession,
    show_brief: ShowBrief,
    stage: ApprovalStage,
    *,
    actor_sub: str,
    checklist_snapshot: dict[str, Any] | None = None,
) -> ShowApproval:
    """Reject halts the whole pipeline — the brief moves to rejected
    regardless of which stage rejected it, not just the rejecting stage.
    """
    approval = await _get_actionable_approval(db, show_brief, stage)

    approval.status = ApprovalStatus.REJECTED
    approval.approved_by = actor_sub
    approval.approved_at = datetime.now(UTC)
    approval.checklist_snapshot = checklist_snapshot

    show_brief.status = ShowBriefStatus.REJECTED

    await db.flush()
    await db.refresh(approval)

    await approval_notifications.notify_stage_rejected(show_brief, stage)
    return approval
