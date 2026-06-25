from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class WeeklyAnalyticsReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    week_start_date: date
    top_shows: list[dict[str, Any]]
    top_topics: list[dict[str, Any]]
    underperformers: list[dict[str, Any]]
    generated_at: datetime
