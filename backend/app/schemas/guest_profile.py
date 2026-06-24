from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.guest_profile import OnCameraComfort


class GuestProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    title: str
    domain_expertise: list[str]
    social_presence: str
    previous_appearances: int
    on_camera_comfort: OnCameraComfort
    language_preference: str
