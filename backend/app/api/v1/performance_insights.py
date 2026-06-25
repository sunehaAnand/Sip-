from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.schemas.performance_insights import PerformanceInsightsResponse
from app.services import performance_insights as service
from app.services import show_brief as show_brief_service
from app.services.ai_confidence import LowConfidenceError

router = APIRouter(
    prefix="/show-briefs/{brief_id}/performance-insights", tags=["performance-insights"]
)

# Same read access as analytics-snapshots/metabase-embed (POL-SIP-056/058):
# analytics_lead owns M13, distribution_lead needs to see how their own
# published shows are performing.
_can_read = require_roles("analytics_lead", "distribution_lead")


@router.get("", response_model=PerformanceInsightsResponse)
async def get_performance_insights(
    brief_id: UUID,
    week_start: date,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> PerformanceInsightsResponse:
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")

    try:
        return await service.generate_performance_insights(db, brief, week_start)
    except service.NoPerformanceDataError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except LowConfidenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
