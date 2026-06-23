from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.intelligence_source import SourceType


class IntelligenceSourceBase(BaseModel):
    name: str
    type: SourceType
    url: str | None = None
    language: str
    region: str
    reliability_grade: str
    active: bool = True


class IntelligenceSourceCreate(IntelligenceSourceBase):
    pass


class IntelligenceSourceUpdate(BaseModel):
    name: str | None = None
    type: SourceType | None = None
    url: str | None = None
    language: str | None = None
    region: str | None = None
    reliability_grade: str | None = None
    active: bool | None = None


class IntelligenceSourceRead(IntelligenceSourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    updated_at: datetime
