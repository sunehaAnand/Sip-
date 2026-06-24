from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.guest_profile import GuestProfileRead


class GuestRecommendationRequest(BaseModel):
    topic: str
    episode_number: int
    angle: str
    past_guest_ids: list[UUID] = Field(default_factory=list)


class RankedGuest(BaseModel):
    guest: GuestProfileRead
    match_score: int
    justification: str


class GuestRecommendationResponse(BaseModel):
    ranked_guests: list[RankedGuest]
    confidence: int
