from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.equipment_item import EquipmentStatus, EquipmentType


class EquipmentItemBase(BaseModel):
    name: str
    equipment_type: EquipmentType
    serial_number: str | None = None
    status: EquipmentStatus = EquipmentStatus.AVAILABLE
    notes: str | None = None


class EquipmentItemCreate(EquipmentItemBase):
    pass


class EquipmentItemUpdate(BaseModel):
    name: str | None = None
    equipment_type: EquipmentType | None = None
    serial_number: str | None = None
    status: EquipmentStatus | None = None
    notes: str | None = None


class EquipmentItemRead(EquipmentItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
