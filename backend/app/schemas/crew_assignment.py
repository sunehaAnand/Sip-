from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.crew_assignment import CrewRole


class CrewAssignmentBase(BaseModel):
    crew_member_name: str
    crew_member_contact: str
    role: CrewRole
    call_time: datetime
    wrap_time: datetime
    location: str
    notes: str | None = None
    confirmed: bool = False


class CrewAssignmentCreate(CrewAssignmentBase):
    pass


class CrewAssignmentUpdate(BaseModel):
    crew_member_name: str | None = None
    crew_member_contact: str | None = None
    role: CrewRole | None = None
    call_time: datetime | None = None
    wrap_time: datetime | None = None
    location: str | None = None
    notes: str | None = None
    confirmed: bool | None = None


class CrewAssignmentRead(CrewAssignmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    created_by: str
    created_at: datetime
    updated_at: datetime
