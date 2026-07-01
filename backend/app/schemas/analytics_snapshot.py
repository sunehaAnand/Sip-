from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AnalyticsSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    publish_job_id: UUID
    reach: int
    watch_time_pct: float
    retention_rate: float
    shares: int
    comments: int
    ctr: float
    new_followers: int
    captured_at: datetime
    created_at: datetime
