from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.show_brief import ShowBriefStatus

# status is deliberately excluded from ShowBriefUpdate: CLAUDE.md §10 requires
# the 3-stage approval sequence to be enforced at the API level, not just the
# UI. Letting a raw PATCH set status would bypass that gate entirely — status
# only ever changes via /submit and the approval workflow's
# approve/reject endpoints (POL-SIP-028).


class ShowBriefSegment(BaseModel):
    name: str
    duration_min: int
    description: str


class ShowBriefBase(BaseModel):
    content_item_id: UUID
    format_id: UUID
    title: str
    topic: str
    angle: str
    why_selected: str
    why_now: str
    why_important: str
    what_impact: str
    what_awareness: str
    audience_profile: str
    episode_number: int
    segments: list[ShowBriefSegment] | None = None


class ShowBriefCreate(ShowBriefBase):
    pass


class ShowBriefUpdate(BaseModel):
    title: str | None = None
    topic: str | None = None
    angle: str | None = None
    why_selected: str | None = None
    why_now: str | None = None
    why_important: str | None = None
    what_impact: str | None = None
    what_awareness: str | None = None
    audience_profile: str | None = None
    episode_number: int | None = None
    segments: list[ShowBriefSegment] | None = None


class ShowBriefRead(ShowBriefBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: ShowBriefStatus
    created_by: str
    created_at: datetime
    updated_at: datetime
