from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations import f3_files
from app.models.training_video import TrainingVideo


def _object_key(file_name: str) -> str:
    return f"training-videos/{uuid4()}_{file_name}"


async def get_training_video(db: AsyncSession, video_id: UUID) -> TrainingVideo | None:
    return await db.get(TrainingVideo, video_id)


async def list_training_videos(
    db: AsyncSession, *, sop_document_id: UUID | None
) -> list[TrainingVideo]:
    result = await db.execute(
        select(TrainingVideo)
        .where(TrainingVideo.sop_document_id == sop_document_id)
        .order_by(TrainingVideo.created_at)
    )
    return list(result.scalars().all())


async def create_training_video(
    db: AsyncSession,
    *,
    sop_document_id: UUID | None,
    title: str,
    uploaded_by: str,
    video_url: str | None = None,
    file_name: str | None = None,
    content_type: str | None = None,
    content: bytes | None = None,
) -> TrainingVideo:
    if video_url is None and content is None:
        raise ValueError("A training video needs either a video_url or an uploaded file")

    file_key = None
    if content is not None:
        assert file_name is not None and content_type is not None
        file_key = await f3_files.upload_file(
            key=_object_key(file_name), content=content, content_type=content_type
        )

    video = TrainingVideo(
        sop_document_id=sop_document_id,
        title=title,
        video_url=video_url,
        file_key=file_key,
        file_name=file_name if content is not None else None,
        content_type=content_type if content is not None else None,
        uploaded_by=uploaded_by,
    )
    db.add(video)
    await db.flush()
    await db.refresh(video)
    return video


async def download_training_video_content(video: TrainingVideo) -> bytes:
    if video.file_key is None:
        raise ValueError(f"TrainingVideo {video.id} has no uploaded file (it's an external URL)")
    return await f3_files.download_file(key=video.file_key)
