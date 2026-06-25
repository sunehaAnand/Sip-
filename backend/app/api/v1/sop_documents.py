from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.models.sop_document import SopLayer
from app.schemas.sop_document import SopDocumentRead, SopDocumentUpdate
from app.services import sop_document as service

router = APIRouter(prefix="/sops", tags=["sop-documents"])

# trainer owns M14 per CLAUDE.md's role table.
_can_manage = require_roles("trainer")


async def _get_sop_or_404(db: AsyncSession, sop_id: UUID):
    sop = await service.get_sop_document(db, sop_id)
    if sop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SOP document not found")
    return sop


@router.post("", response_model=SopDocumentRead, status_code=status.HTTP_201_CREATED)
async def create_sop_document(
    layer: SopLayer = Form(...),
    module_ref: str = Form(...),
    title: str = Form(...),
    parent_id: str | None = Form(None),
    file: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> SopDocumentRead:
    content = await file.read() if file is not None else None

    try:
        sop = await service.create_sop_document(
            db,
            layer=layer,
            parent_id=UUID(parent_id) if parent_id else None,
            module_ref=module_ref,
            title=title,
            created_by=current_user.sub,
            file_name=file.filename if file is not None else None,
            content_type=file.content_type if file is not None else None,
            content=content,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = SopDocumentRead.model_validate(sop)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="sop_document.created",
        entity_type="SopDocument",
        entity_id=sop.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[SopDocumentRead])
async def list_sop_documents(
    parent_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> list[SopDocumentRead]:
    sops = await service.list_sop_documents(db, parent_id=parent_id)
    return [SopDocumentRead.model_validate(s) for s in sops]


@router.get("/{sop_id}", response_model=SopDocumentRead)
async def get_sop_document(
    sop_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> SopDocumentRead:
    sop = await _get_sop_or_404(db, sop_id)
    return SopDocumentRead.model_validate(sop)


@router.get("/{sop_id}/download")
async def download_sop_document(
    sop_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> Response:
    sop = await _get_sop_or_404(db, sop_id)
    try:
        content = await service.download_sop_document_content(sop)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return Response(
        content=content,
        media_type=sop.content_type or "application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{sop.file_name}"'},
    )


@router.patch("/{sop_id}", response_model=SopDocumentRead)
async def update_sop_document(
    sop_id: UUID,
    payload: SopDocumentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> SopDocumentRead:
    sop = await _get_sop_or_404(db, sop_id)
    before = SopDocumentRead.model_validate(sop).model_dump(mode="json")

    try:
        updated = await service.update_sop_document(
            db, sop, title=payload.title, module_ref=payload.module_ref
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = SopDocumentRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="sop_document.updated",
        entity_type="SopDocument",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.post("/{sop_id}/publish", response_model=SopDocumentRead)
async def publish_sop_document(
    sop_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> SopDocumentRead:
    sop = await _get_sop_or_404(db, sop_id)
    before = SopDocumentRead.model_validate(sop).model_dump(mode="json")

    try:
        published = await service.publish_sop_document(db, sop)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = SopDocumentRead.model_validate(published)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="sop_document.published",
        entity_type="SopDocument",
        entity_id=published.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.post(
    "/{sop_id}/versions", response_model=SopDocumentRead, status_code=status.HTTP_201_CREATED
)
async def create_sop_document_version(
    sop_id: UUID,
    title: str | None = Form(None),
    file: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> SopDocumentRead:
    existing = await _get_sop_or_404(db, sop_id)
    before = SopDocumentRead.model_validate(existing).model_dump(mode="json")
    content = await file.read() if file is not None else None

    try:
        new_version = await service.create_new_version(
            db,
            existing,
            created_by=current_user.sub,
            title=title,
            file_name=file.filename if file is not None else None,
            content_type=file.content_type if file is not None else None,
            content=content,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = SopDocumentRead.model_validate(new_version)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="sop_document.new_version",
        entity_type="SopDocument",
        entity_id=new_version.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result
