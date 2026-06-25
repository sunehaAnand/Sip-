import random
from datetime import UTC, date, datetime, timedelta

import pytest

from app.models.weekly_analytics_report import WeeklyAnalyticsReport


def _unique_monday() -> date:
    base = date(2032, 1, 5)  # a Monday, a different base year than other test files
    return base + timedelta(weeks=random.randint(0, 200_000))


@pytest.mark.asyncio
async def test_analytics_lead_can_list_and_get_report(
    async_client, db_session, set_current_user
) -> None:
    week_start = _unique_monday()
    report = WeeklyAnalyticsReport(
        week_start_date=week_start,
        top_shows=[{"show_brief_id": "x", "title": "Tax Reform Special", "total_reach": 1000}],
        top_topics=[{"topic": "Tax Reform", "total_reach": 1000}],
        underperformers=[],
        generated_at=datetime.now(UTC),
    )
    db_session.add(report)
    await db_session.commit()

    set_current_user("analytics-1", {"analytics_lead"})

    list_resp = await async_client.get("/api/v1/analytics/weekly-reports")
    assert list_resp.status_code == 200
    assert any(r["week_start_date"] == week_start.isoformat() for r in list_resp.json())

    get_resp = await async_client.get(f"/api/v1/analytics/weekly-reports/{week_start.isoformat()}")
    assert get_resp.status_code == 200
    assert get_resp.json()["top_shows"][0]["title"] == "Tax Reform Special"


@pytest.mark.asyncio
async def test_get_returns_404_for_a_week_with_no_report(
    async_client, set_current_user
) -> None:
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(
        f"/api/v1/analytics/weekly-reports/{_unique_monday().isoformat()}"
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access(async_client, set_current_user) -> None:
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.get("/api/v1/analytics/weekly-reports")
    assert resp.status_code == 403
