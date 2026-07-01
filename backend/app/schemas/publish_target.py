from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.publish_target import Platform


class PublishTargetBase(BaseModel):
    name: str
    platform: Platform
    account_identifier: str
    credential_vault_ref: str
    active: bool = True


class PublishTargetCreate(PublishTargetBase):
    pass


class PublishTargetUpdate(BaseModel):
    name: str | None = None
    account_identifier: str | None = None
    credential_vault_ref: str | None = None
    active: bool | None = None


class PublishTargetRead(PublishTargetBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
