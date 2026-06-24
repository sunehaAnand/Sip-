from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.script import ScriptStage


class ScriptCreateRequest(BaseModel):
    content: str


class ScriptAdvanceRequest(BaseModel):
    content: str
    stage: ScriptStage


class ScriptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    stage: ScriptStage
    content: str
    diff: str | None
    version: int
    supersedes_id: UUID | None
    is_latest: bool
    author: str
    created_at: datetime
    updated_at: datetime
