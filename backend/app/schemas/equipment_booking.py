from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EquipmentBookingCreate(BaseModel):
    show_brief_id: UUID
    call_time: datetime
    wrap_time: datetime
    notes: str | None = None


class EquipmentBookingUpdate(BaseModel):
    show_brief_id: UUID | None = None
    call_time: datetime | None = None
    wrap_time: datetime | None = None
    notes: str | None = None


class EquipmentBookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    equipment_item_id: UUID
    show_brief_id: UUID
    call_time: datetime
    wrap_time: datetime
    notes: str | None
    booked_by: str
    created_at: datetime
    updated_at: datetime
