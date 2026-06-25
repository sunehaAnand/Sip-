from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.schemas.weekly_analytics_report import WeeklyAnalyticsReportRead
from app.services import weekly_analytics as service

router = APIRouter(prefix="/analytics/weekly-reports", tags=["weekly-analytics-reports"])

# analytics_lead owns M13 per CLAUDE.md's role table.
_can_read = require_roles("analytics_lead")


@router.get("", response_model=list[WeeklyAnalyticsReportRead])
async def list_weekly_reports(
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[WeeklyAnalyticsReportRead]:
    reports = await service.list_weekly_reports(db)
    return [WeeklyAnalyticsReportRead.model_validate(r) for r in reports]


@router.get("/{week_start_date}", response_model=WeeklyAnalyticsReportRead)
async def get_weekly_report(
    week_start_date: date,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> WeeklyAnalyticsReportRead:
    report = await service.get_weekly_report(db, week_start_date)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No weekly analytics report exists for that week",
        )
    return WeeklyAnalyticsReportRead.model_validate(report)
