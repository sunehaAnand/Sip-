from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.guest_profile import OnCameraComfort


class GuestProfileBase(BaseModel):
    name: str
    title: str
    domain_expertise: list[str]
    social_presence: str
    previous_appearances: int = 0
    on_camera_comfort: OnCameraComfort
    language_preference: str
    email: str | None = None
    whatsapp_phone: str | None = None


class GuestProfileCreate(GuestProfileBase):
    pass


class GuestProfileUpdate(BaseModel):
    name: str | None = None
    title: str | None = None
    domain_expertise: list[str] | None = None
    social_presence: str | None = None
    previous_appearances: int | None = None
    on_camera_comfort: OnCameraComfort | None = None
    language_preference: str | None = None
    email: str | None = None
    whatsapp_phone: str | None = None


class GuestProfileRead(GuestProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
