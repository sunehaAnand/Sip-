from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.checklist import ChecklistCreate, ChecklistProgressRead, ChecklistRead
from app.services import checklist as service
from app.services import sop_document as sop_document_service

sop_router = APIRouter(prefix="/sops/{sop_id}/checklists", tags=["checklists"])
router = APIRouter(prefix="/checklists", tags=["checklists"])

# trainer owns M14 creation per CLAUDE.md's role table; tracking your own
# progress through a checklist isn't a trainer-only action — it's
# whoever the checklist is assigned to, which could be any role.
_can_manage = require_roles("trainer")
_any_authenticated_user = require_roles()


async def _get_sop_or_404(db: AsyncSession, sop_id: UUID):
    sop = await sop_document_service.get_sop_document(db, sop_id)
    if sop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SOP document not found")
    return sop


async def _get_checklist_or_404(db: AsyncSession, checklist_id: UUID):
    checklist = await service.get_checklist(db, checklist_id)
    if checklist is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Checklist not found")
    return checklist


@sop_router.post("", response_model=ChecklistRead, status_code=status.HTTP_201_CREATED)
async def create_checklist(
    sop_id: UUID,
    payload: ChecklistCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> ChecklistRead:
    await _get_sop_or_404(db, sop_id)

    checklist = await service.create_checklist(
        db,
        sop_document_id=sop_id,
        title=payload.title,
        items=payload.items,
        created_by=current_user.sub,
    )
    result = ChecklistRead.model_validate(checklist)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="checklist.created",
        entity_type="Checklist",
        entity_id=checklist.id,
        after=result.model_dump(mode="json"),
    )
    return result


@sop_router.get("", response_model=list[ChecklistRead])
async def list_checklists(
    sop_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_any_authenticated_user),
) -> list[ChecklistRead]:
    await _get_sop_or_404(db, sop_id)
    checklists = await service.list_checklists_for_sop(db, sop_id)
    return [ChecklistRead.model_validate(c) for c in checklists]


@router.get("/{checklist_id}", response_model=ChecklistRead)
async def get_checklist(
    checklist_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_any_authenticated_user),
) -> ChecklistRead:
    checklist = await _get_checklist_or_404(db, checklist_id)
    return ChecklistRead.model_validate(checklist)


@router.get("/{checklist_id}/progress", response_model=ChecklistProgressRead)
async def get_my_progress(
    checklist_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_any_authenticated_user),
) -> ChecklistProgressRead:
    await _get_checklist_or_404(db, checklist_id)
    progress = await service.get_progress(db, checklist_id, user_sub=current_user.sub)
    if progress is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No progress recorded yet for this checklist",
        )
    return ChecklistProgressRead.model_validate(progress)


@router.post("/{checklist_id}/items/{item_index}/complete", response_model=ChecklistProgressRead)
async def mark_item_complete(
    checklist_id: UUID,
    item_index: int,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_any_authenticated_user),
) -> ChecklistProgressRead:
    checklist = await _get_checklist_or_404(db, checklist_id)

    try:
        progress = await service.set_item_completion(
            db, checklist, user_sub=current_user.sub, item_index=item_index, completed=True
        )
    except service.InvalidItemIndexError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    return ChecklistProgressRead.model_validate(progress)


@router.post(
    "/{checklist_id}/items/{item_index}/incomplete", response_model=ChecklistProgressRead
)
async def mark_item_incomplete(
    checklist_id: UUID,
    item_index: int,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_any_authenticated_user),
) -> ChecklistProgressRead:
    checklist = await _get_checklist_or_404(db, checklist_id)

    try:
        progress = await service.set_item_completion(
            db, checklist, user_sub=current_user.sub, item_index=item_index, completed=False
        )
    except service.InvalidItemIndexError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    return ChecklistProgressRead.model_validate(progress)
