from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.posting_decision import PostingDecisionStatus, PostingJustification


class PostingDecisionCreate(BaseModel):
    publish_target_id: UUID
    justification: PostingJustification
    reason: str = Field(min_length=1)
    planned_post_time: datetime
    is_override: bool = False


class PostingDecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    publish_target_id: UUID
    justification: PostingJustification
    reason: str
    planned_post_time: datetime
    is_override: bool
    status: PostingDecisionStatus
    decided_by: str
    override_reviewed_by: str | None
    override_reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime
