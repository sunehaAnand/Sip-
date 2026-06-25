from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.schemas.analytics_snapshot import AnalyticsSnapshotRead
from app.services import analytics_ingestion as service
from app.services import publish_job as publish_job_service
from app.services import show_brief as show_brief_service

router = APIRouter(
    prefix="/show-briefs/{brief_id}/publish-jobs/{job_id}/analytics-snapshots",
    tags=["analytics-snapshots"],
)

# analytics_lead owns M13 per CLAUDE.md's role table; distribution_lead
# (M11-M12) also needs to see how their own publish jobs are performing.
_can_read = require_roles("analytics_lead", "distribution_lead")


async def _get_job_or_404(db: AsyncSession, brief_id: UUID, job_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")

    job = await publish_job_service.get_publish_job(db, job_id)
    if job is None or job.show_brief_id != brief_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publish job not found")
    return job


@router.get("", response_model=list[AnalyticsSnapshotRead])
async def list_analytics_snapshots(
    brief_id: UUID,
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[AnalyticsSnapshotRead]:
    await _get_job_or_404(db, brief_id, job_id)
    snapshots = await service.list_snapshots_for_job(db, job_id)
    return [AnalyticsSnapshotRead.model_validate(s) for s in snapshots]


@router.get("/latest", response_model=AnalyticsSnapshotRead)
async def get_latest_analytics_snapshot(
    brief_id: UUID,
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> AnalyticsSnapshotRead:
    await _get_job_or_404(db, brief_id, job_id)
    snapshot = await service.get_latest_snapshot(db, job_id)
    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No analytics snapshot exists yet for this publish job",
        )
    return AnalyticsSnapshotRead.model_validate(snapshot)
