from uuid import UUID

from pydantic import BaseModel

from app.schemas.show_brief import ShowBriefSegment


class BriefDraftRequest(BaseModel):
    content_item_id: UUID
    format_id: UUID
    angle: str


class BriefDraftResponse(BaseModel):
    title: str
    why_selected: str
    why_now: str
    why_important: str
    what_impact: str
    what_awareness: str
    audience_profile: str
    segments: list[ShowBriefSegment]
    confidence: int
