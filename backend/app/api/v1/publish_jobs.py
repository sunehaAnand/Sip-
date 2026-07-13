from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.publish_job import PublishJobCreate, PublishJobRead
from app.services import publish_job as service
from app.services import publish_target as publish_target_service
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/publish-jobs", tags=["publish-jobs"])

# distribution_lead owns M11-M12 per CLAUDE.md's role table; no
# publish-job-specific role exists.
_can_manage = require_roles("distribution_lead")
# analytics_lead (M13) needs to read jobs to reach their analytics-snapshots
# (nested under /publish-jobs/{job_id}/...) but has no business creating or
# cancelling one.
_can_read = require_roles("distribution_lead", "analytics_lead")


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


async def _get_job_or_404(db: AsyncSession, brief_id: UUID, job_id: UUID):
    job = await service.get_publish_job(db, job_id)
    if job is None or job.show_brief_id != brief_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publish job not found")
    return job


@router.post("", response_model=PublishJobRead, status_code=status.HTTP_201_CREATED)
async def create_publish_job(
    brief_id: UUID,
    payload: PublishJobCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> PublishJobRead:
    brief = await _get_brief_or_404(db, brief_id)
    target = await publish_target_service.get_publish_target(db, payload.publish_target_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Publish target not found"
        )
    if not target.active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Publish target {target.name!r} is inactive",
        )

    try:
        job = await service.create_publish_job(db, brief, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = PublishJobRead.model_validate(job)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="publish_job.created",
        entity_type="PublishJob",
        entity_id=job.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[PublishJobRead])
async def list_publish_jobs(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[PublishJobRead]:
    await _get_brief_or_404(db, brief_id)
    jobs = await service.list_publish_jobs_for_brief(db, brief_id)
    return [PublishJobRead.model_validate(j) for j in jobs]


@router.get("/{job_id}", response_model=PublishJobRead)
async def get_publish_job(
    brief_id: UUID,
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> PublishJobRead:
    await _get_brief_or_404(db, brief_id)
    job = await _get_job_or_404(db, brief_id, job_id)
    return PublishJobRead.model_validate(job)


@router.post("/{job_id}/cancel", response_model=PublishJobRead)
async def cancel_publish_job(
    brief_id: UUID,
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> PublishJobRead:
    await _get_brief_or_404(db, brief_id)
    job = await _get_job_or_404(db, brief_id, job_id)
    before = PublishJobRead.model_validate(job).model_dump(mode="json")

    try:
        cancelled = await service.cancel_publish_job(db, job)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = PublishJobRead.model_validate(cancelled)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="publish_job.cancelled",
        entity_type="PublishJob",
        entity_id=cancelled.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result
