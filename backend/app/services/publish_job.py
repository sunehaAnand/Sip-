from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broadcast_approval import BroadcastApprovalStatus
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.show_brief import ShowBrief
from app.schemas.publish_job import PublishJobCreate
from app.services import broadcast_approval as broadcast_approval_service

_CANCELLABLE_STATUSES = {PublishJobStatus.QUEUED, PublishJobStatus.SCHEDULED}


async def get_publish_job(db: AsyncSession, job_id: UUID) -> PublishJob | None:
    return await db.get(PublishJob, job_id)


async def list_publish_jobs_for_brief(db: AsyncSession, show_brief_id: UUID) -> list[PublishJob]:
    result = await db.execute(
        select(PublishJob)
        .where(PublishJob.show_brief_id == show_brief_id)
        .order_by(PublishJob.created_at)
    )
    return list(result.scalars().all())


async def _assert_broadcast_cleared(db: AsyncSession, show_brief_id: UUID) -> None:
    """CLAUDE.md's pipeline order is M10 broadcast approval before M11
    publishing — "nothing enters production without completing the prior
    stage" (§1) applies just as much going into distribution. Unlike most
    of the M07-M09 entities built so far, M10 (POL-SIP-048) gives this a
    real, checkable state instead of another gap to live with.
    """
    gates = await broadcast_approval_service.get_gates(db, show_brief_id)
    all_cleared = len(gates) == len(broadcast_approval_service.GATE_ORDER) and all(
        gate.status is BroadcastApprovalStatus.CLEARED for gate in gates
    )
    if not all_cleared:
        raise ValueError(
            f"ShowBrief {show_brief_id} cannot be queued for publishing: all 3 "
            "broadcast approval gates must be cleared first"
        )


async def create_publish_job(
    db: AsyncSession, show_brief: ShowBrief, payload: PublishJobCreate
) -> PublishJob:
    await _assert_broadcast_cleared(db, show_brief.id)

    status = PublishJobStatus.SCHEDULED if payload.scheduled_at else PublishJobStatus.QUEUED
    job = PublishJob(
        show_brief_id=show_brief.id,
        status=status,
        **payload.model_dump(),
    )
    db.add(job)
    await db.flush()
    await db.refresh(job)
    return job


async def cancel_publish_job(db: AsyncSession, job: PublishJob) -> PublishJob:
    if job.status not in _CANCELLABLE_STATUSES:
        raise ValueError(
            f"Publish job {job.id} is {job.status.value}, cannot cancel it from this state"
        )

    job.status = PublishJobStatus.CANCELLED
    await db.flush()
    await db.refresh(job)
    return job
