from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.models.qc_checklist import QCChecklistItem
from app.schemas.qc_checklist import QCChecklistRead, QCSignOffRequest
from app.services import edit_version as edit_version_service
from app.services import qc_checklist as service
from app.services import show_brief as show_brief_service

router = APIRouter(
    prefix="/show-briefs/{brief_id}/edit-versions/{version_id}/qc", tags=["qc-checklist"]
)

# editor performs QC sign-off per CLAUDE.md's role table ("Editors —
# post-production edit pipeline, QC sign-off") — unlike GoNoGoCheck and
# EditVersion sign-off, there's no separation-of-duties requirement here.
# production_manager owns M07-M09 broadly; executive_producer gets
# read-only oversight, matching the edit_versions read permission.
_can_manage = require_roles("editor", "production_manager")
_can_read = require_roles("editor", "production_manager", "executive_producer")


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


async def _get_edit_version_or_404(db: AsyncSession, brief_id: UUID, version_id: UUID):
    version = await edit_version_service.get_edit_version(db, version_id)
    if version is None or version.show_brief_id != brief_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Edit version not found"
        )
    return version


async def _get_checklist_or_404(db: AsyncSession, version_id: UUID):
    checklist = await service.get_qc_checklist_for_version(db, version_id)
    if checklist is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No QC checklist exists for this edit version",
        )
    return checklist


@router.post("", response_model=QCChecklistRead, status_code=status.HTTP_201_CREATED)
async def create_qc_checklist(
    brief_id: UUID,
    version_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> QCChecklistRead:
    await _get_brief_or_404(db, brief_id)
    version = await _get_edit_version_or_404(db, brief_id, version_id)

    try:
        checklist = await service.create_qc_checklist(db, edit_version=version)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = QCChecklistRead.model_validate(checklist)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="qc_checklist.created",
        entity_type="QCChecklist",
        entity_id=checklist.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=QCChecklistRead)
async def get_qc_checklist(
    brief_id: UUID,
    version_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> QCChecklistRead:
    await _get_brief_or_404(db, brief_id)
    await _get_edit_version_or_404(db, brief_id, version_id)
    checklist = await _get_checklist_or_404(db, version_id)
    return QCChecklistRead.model_validate(checklist)


@router.post("/items/{item}/sign-off", response_model=QCChecklistRead)
async def sign_off_qc_item(
    brief_id: UUID,
    version_id: UUID,
    item: QCChecklistItem,
    payload: QCSignOffRequest,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> QCChecklistRead:
    await _get_brief_or_404(db, brief_id)
    await _get_edit_version_or_404(db, brief_id, version_id)
    checklist = await _get_checklist_or_404(db, version_id)
    before = QCChecklistRead.model_validate(checklist).model_dump(mode="json")

    updated = await service.sign_off_item(
        db,
        checklist,
        item,
        passed=payload.passed,
        notes=payload.notes,
        signed_off_by=current_user.sub,
    )

    result = QCChecklistRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="qc_checklist.item_signed_off",
        entity_type="QCChecklist",
        entity_id=updated.id,
        before=before,
        after={
            **result.model_dump(mode="json"),
            "item": item.value,
            "passed": payload.passed,
        },
    )
    return result
