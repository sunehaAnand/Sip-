import json
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.models.edit_version import EditLevel
from app.schemas.edit_version import EditVersionRead
from app.services import edit_version as service
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/edit-versions", tags=["edit-versions"])

# editor owns M09's edit pipeline per CLAUDE.md's role table;
# production_manager owns M07-M09 broadly. Sign-off (separation of
# duties from the person doing the editing) goes to executive_producer
# + production_manager instead.
_can_edit = require_roles("editor", "production_manager")
_can_read = require_roles("editor", "production_manager", "executive_producer")
_can_sign_off = require_roles("executive_producer", "production_manager")


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


async def _get_latest_or_404(db: AsyncSession, brief_id: UUID):
    version = await service.get_latest_edit_version(db, brief_id)
    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No edit version exists for this show brief",
        )
    return version


async def _get_version_or_404(db: AsyncSession, brief_id: UUID, version_id: UUID):
    version = await service.get_edit_version(db, version_id)
    if version is None or version.show_brief_id != brief_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Edit version not found"
        )
    return version


@router.post("", response_model=EditVersionRead, status_code=status.HTTP_201_CREATED)
async def create_edit_version(
    brief_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_edit),
) -> EditVersionRead:
    await _get_brief_or_404(db, brief_id)
    content = await file.read()

    try:
        version = await service.create_initial_edit_version(
            db,
            show_brief_id=brief_id,
            file_name=file.filename or "untitled",
            content_type=file.content_type or "application/octet-stream",
            content=content,
            uploaded_by=current_user.sub,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = EditVersionRead.model_validate(version)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="edit_version.created",
        entity_type="EditVersion",
        entity_id=version.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.post("/advance", response_model=EditVersionRead)
async def advance_or_revise_edit_version(
    brief_id: UUID,
    level: EditLevel = Form(...),
    diff_metadata: str | None = Form(None),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_edit),
) -> EditVersionRead:
    await _get_brief_or_404(db, brief_id)
    existing = await _get_latest_or_404(db, brief_id)
    before = EditVersionRead.model_validate(existing).model_dump(mode="json")
    content = await file.read()

    parsed_diff_metadata = None
    if diff_metadata is not None:
        try:
            parsed_diff_metadata = json.loads(diff_metadata)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="diff_metadata must be valid JSON",
            ) from exc

    try:
        new_version = await service.advance_or_revise_edit_version(
            db,
            existing,
            file_name=file.filename or "untitled",
            content_type=file.content_type or "application/octet-stream",
            content=content,
            level=level,
            diff_metadata=parsed_diff_metadata,
            uploaded_by=current_user.sub,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = EditVersionRead.model_validate(new_version)
    if new_version.level == existing.level:
        action = "edit_version.revised"
    else:
        action = "edit_version.level_advanced"
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action=action,
        entity_type="EditVersion",
        entity_id=new_version.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[EditVersionRead])
async def list_edit_versions(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[EditVersionRead]:
    await _get_brief_or_404(db, brief_id)
    versions = await service.list_edit_versions(db, brief_id)
    return [EditVersionRead.model_validate(v) for v in versions]


@router.get("/latest", response_model=EditVersionRead)
async def get_latest_edit_version(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> EditVersionRead:
    await _get_brief_or_404(db, brief_id)
    version = await _get_latest_or_404(db, brief_id)
    return EditVersionRead.model_validate(version)


@router.get("/{version_id}", response_model=EditVersionRead)
async def get_edit_version(
    brief_id: UUID,
    version_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> EditVersionRead:
    await _get_brief_or_404(db, brief_id)
    version = await _get_version_or_404(db, brief_id, version_id)
    return EditVersionRead.model_validate(version)


@router.get("/{version_id}/download")
async def download_edit_version(
    brief_id: UUID,
    version_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> Response:
    await _get_brief_or_404(db, brief_id)
    version = await _get_version_or_404(db, brief_id, version_id)
    content = await service.download_edit_version_content(version)
    return Response(
        content=content,
        media_type=version.content_type,
        headers={"Content-Disposition": f'attachment; filename="{version.file_name}"'},
    )


@router.post("/{version_id}/sign-off", response_model=EditVersionRead)
async def sign_off_edit_version(
    brief_id: UUID,
    version_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_sign_off),
) -> EditVersionRead:
    await _get_brief_or_404(db, brief_id)
    version = await _get_version_or_404(db, brief_id, version_id)
    before = EditVersionRead.model_validate(version).model_dump(mode="json")

    signed = await service.sign_off_edit_version(db, version, signed_off_by=current_user.sub)

    result = EditVersionRead.model_validate(signed)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="edit_version.signed_off",
        entity_type="EditVersion",
        entity_id=signed.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result
