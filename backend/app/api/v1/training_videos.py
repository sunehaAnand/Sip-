from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.training_video import TrainingVideoRead
from app.services import sop_document as sop_document_service
from app.services import training_video as service

sop_router = APIRouter(prefix="/sops/{sop_id}/training-videos", tags=["training-videos"])
router = APIRouter(prefix="/training-videos", tags=["training-videos"])

# trainer owns M14 per CLAUDE.md's role table; watching a catalog video
# isn't trainer-only.
_can_manage = require_roles("trainer")
_any_authenticated_user = require_roles()


async def _get_sop_or_404(db: AsyncSession, sop_id: UUID):
    sop = await sop_document_service.get_sop_document(db, sop_id)
    if sop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SOP document not found")
    return sop


async def _get_video_or_404(db: AsyncSession, video_id: UUID):
    video = await service.get_training_video(db, video_id)
    if video is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Training video not found"
        )
    return video


@sop_router.post("", response_model=TrainingVideoRead, status_code=status.HTTP_201_CREATED)
async def create_training_video_for_sop(
    sop_id: UUID,
    title: str = Form(...),
    video_url: str | None = Form(None),
    file: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> TrainingVideoRead:
    await _get_sop_or_404(db, sop_id)
    content = await file.read() if file is not None else None

    try:
        video = await service.create_training_video(
            db,
            sop_document_id=sop_id,
            title=title,
            uploaded_by=current_user.sub,
            video_url=video_url,
            file_name=file.filename if file is not None else None,
            content_type=file.content_type if file is not None else None,
            content=content,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    result = TrainingVideoRead.model_validate(video)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="training_video.created",
        entity_type="TrainingVideo",
        entity_id=video.id,
        after=result.model_dump(mode="json"),
    )
    return result


@sop_router.get("", response_model=list[TrainingVideoRead])
async def list_training_videos_for_sop(
    sop_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_any_authenticated_user),
) -> list[TrainingVideoRead]:
    await _get_sop_or_404(db, sop_id)
    videos = await service.list_training_videos(db, sop_document_id=sop_id)
    return [TrainingVideoRead.model_validate(v) for v in videos]


@router.get("/{video_id}", response_model=TrainingVideoRead)
async def get_training_video(
    video_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_any_authenticated_user),
) -> TrainingVideoRead:
    video = await _get_video_or_404(db, video_id)
    return TrainingVideoRead.model_validate(video)


@router.get("/{video_id}/download")
async def download_training_video(
    video_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_any_authenticated_user),
) -> Response:
    video = await _get_video_or_404(db, video_id)
    try:
        content = await service.download_training_video_content(video)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return Response(
        content=content,
        media_type=video.content_type or "application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{video.file_name}"'},
    )
