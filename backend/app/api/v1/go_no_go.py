from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.models.go_no_go_check import GoNoGoItem
from app.schemas.go_no_go_check import GoNoGoCheckRead, GoNoGoSignOffRequest
from app.services import go_no_go as service
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/go-no-go", tags=["go-no-go"])

# Same M08 ownership as equipment (POL-SIP-041): production_manager +
# executive_producer, no equipment/go-no-go-specific role exists.
_can_manage = require_roles("production_manager", "executive_producer")


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


async def _get_check_or_404(db: AsyncSession, brief_id: UUID):
    check = await service.get_go_no_go_check_for_brief(db, brief_id)
    if check is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No go/no-go check exists for this show brief",
        )
    return check


@router.post("", response_model=GoNoGoCheckRead, status_code=status.HTTP_201_CREATED)
async def create_go_no_go_check(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> GoNoGoCheckRead:
    await _get_brief_or_404(db, brief_id)

    try:
        check = await service.create_go_no_go_check(db, show_brief_id=brief_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = GoNoGoCheckRead.model_validate(check)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="go_no_go.created",
        entity_type="GoNoGoCheck",
        entity_id=check.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=GoNoGoCheckRead)
async def get_go_no_go_check(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> GoNoGoCheckRead:
    await _get_brief_or_404(db, brief_id)
    check = await _get_check_or_404(db, brief_id)
    return GoNoGoCheckRead.model_validate(check)


@router.post("/items/{item}/sign-off", response_model=GoNoGoCheckRead)
async def sign_off_go_no_go_item(
    brief_id: UUID,
    item: GoNoGoItem,
    payload: GoNoGoSignOffRequest,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> GoNoGoCheckRead:
    await _get_brief_or_404(db, brief_id)
    check = await _get_check_or_404(db, brief_id)
    before = GoNoGoCheckRead.model_validate(check).model_dump(mode="json")

    updated = await service.sign_off_item(
        db,
        check,
        item,
        passed=payload.passed,
        notes=payload.notes,
        signed_off_by=current_user.sub,
    )

    result = GoNoGoCheckRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="go_no_go.item_signed_off",
        entity_type="GoNoGoCheck",
        entity_id=updated.id,
        before=before,
        after={
            **result.model_dump(mode="json"),
            "item": item.value,
            "passed": payload.passed,
        },
    )
    return result
