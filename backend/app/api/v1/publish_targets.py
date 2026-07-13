from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.publish_target import (
    PublishTargetCreate,
    PublishTargetRead,
    PublishTargetUpdate,
)
from app.services import publish_target as service
from app.services.publish_target import DuplicatePublishTargetError

router = APIRouter(prefix="/publish-targets", tags=["publish-targets"])

# distribution_lead owns M11-M12 per CLAUDE.md's role table; no
# publish-target-specific role exists.
_can_manage = require_roles("distribution_lead")
# analytics_lead (M13) needs to resolve target name/platform for the
# analytics it reads, but has no business creating/editing/deleting one.
_can_read = require_roles("distribution_lead", "analytics_lead")


async def _get_target_or_404(db: AsyncSession, target_id: UUID):
    target = await service.get_publish_target(db, target_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Publish target not found"
        )
    return target


@router.post("", response_model=PublishTargetRead, status_code=status.HTTP_201_CREATED)
async def create_publish_target(
    payload: PublishTargetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> PublishTargetRead:
    try:
        target = await service.create_publish_target(db, payload)
    except DuplicatePublishTargetError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = PublishTargetRead.model_validate(target)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="publish_target.created",
        entity_type="PublishTarget",
        entity_id=target.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[PublishTargetRead])
async def list_publish_targets(
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[PublishTargetRead]:
    targets = await service.list_publish_targets(db)
    return [PublishTargetRead.model_validate(t) for t in targets]


@router.get("/{target_id}", response_model=PublishTargetRead)
async def get_publish_target(
    target_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> PublishTargetRead:
    target = await _get_target_or_404(db, target_id)
    return PublishTargetRead.model_validate(target)


@router.patch("/{target_id}", response_model=PublishTargetRead)
async def update_publish_target(
    target_id: UUID,
    payload: PublishTargetUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> PublishTargetRead:
    target = await _get_target_or_404(db, target_id)
    before = PublishTargetRead.model_validate(target).model_dump(mode="json")

    updated = await service.update_publish_target(db, target, payload)
    result = PublishTargetRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="publish_target.updated",
        entity_type="PublishTarget",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.delete("/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_publish_target(
    target_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> None:
    target = await _get_target_or_404(db, target_id)
    before = PublishTargetRead.model_validate(target).model_dump(mode="json")

    await service.delete_publish_target(db, target)

    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="publish_target.deleted",
        entity_type="PublishTarget",
        entity_id=target_id,
        before=before,
    )
