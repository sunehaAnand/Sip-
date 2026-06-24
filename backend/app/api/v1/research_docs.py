from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.research_doc import ResearchDocRead
from app.services import research_doc as service
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/research-docs", tags=["research-docs"])

# M07 research enhancement is research_lead-owned; content_lead also
# attaches research docs while building a brief (CLAUDE.md's role table).
_can_manage = require_roles("content_lead", "research_lead")


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


async def _get_doc_or_404(db: AsyncSession, brief_id: UUID, doc_id: UUID):
    doc = await service.get_research_doc(db, doc_id)
    if doc is None or doc.show_brief_id != brief_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Research document not found"
        )
    return doc


@router.post("", response_model=ResearchDocRead, status_code=status.HTTP_201_CREATED)
async def upload_research_doc(
    brief_id: UUID,
    title: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> ResearchDocRead:
    await _get_brief_or_404(db, brief_id)
    content = await file.read()

    doc = await service.upload_research_doc(
        db,
        show_brief_id=brief_id,
        title=title,
        file_name=file.filename or "untitled",
        content_type=file.content_type or "application/octet-stream",
        content=content,
        uploaded_by=current_user.sub,
    )
    result = ResearchDocRead.model_validate(doc)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="research_doc.uploaded",
        entity_type="ResearchDoc",
        entity_id=doc.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[ResearchDocRead])
async def list_research_docs(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> list[ResearchDocRead]:
    await _get_brief_or_404(db, brief_id)
    docs = await service.list_research_docs(db, brief_id)
    return [ResearchDocRead.model_validate(d) for d in docs]


@router.get("/{doc_id}", response_model=ResearchDocRead)
async def get_research_doc(
    brief_id: UUID,
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> ResearchDocRead:
    await _get_brief_or_404(db, brief_id)
    doc = await _get_doc_or_404(db, brief_id, doc_id)
    return ResearchDocRead.model_validate(doc)


@router.get("/{doc_id}/download")
async def download_research_doc(
    brief_id: UUID,
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> Response:
    await _get_brief_or_404(db, brief_id)
    doc = await _get_doc_or_404(db, brief_id, doc_id)
    content = await service.download_research_doc_content(doc)
    return Response(
        content=content,
        media_type=doc.content_type,
        headers={"Content-Disposition": f'attachment; filename="{doc.file_name}"'},
    )


@router.post(
    "/{doc_id}/versions", response_model=ResearchDocRead, status_code=status.HTTP_201_CREATED
)
async def upload_research_doc_version(
    brief_id: UUID,
    doc_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> ResearchDocRead:
    await _get_brief_or_404(db, brief_id)
    existing = await _get_doc_or_404(db, brief_id, doc_id)
    before = ResearchDocRead.model_validate(existing).model_dump(mode="json")
    content = await file.read()

    try:
        new_doc = await service.upload_new_version(
            db,
            existing,
            file_name=file.filename or "untitled",
            content_type=file.content_type or "application/octet-stream",
            content=content,
            uploaded_by=current_user.sub,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = ResearchDocRead.model_validate(new_doc)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="research_doc.new_version",
        entity_type="ResearchDoc",
        entity_id=new_doc.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result
