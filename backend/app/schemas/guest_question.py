from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.guest_question import QuestionCategory


class GuestQuestionBase(BaseModel):
    category: QuestionCategory
    text: str
    notes: str | None = None
    order_index: int = 0


class GuestQuestionCreate(GuestQuestionBase):
    pass


class GuestQuestionUpdate(BaseModel):
    category: QuestionCategory | None = None
    text: str | None = None
    notes: str | None = None
    order_index: int | None = None


class GuestQuestionRead(GuestQuestionBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    guest_profile_id: UUID
    created_by: str
    created_at: datetime
    updated_at: datetime
