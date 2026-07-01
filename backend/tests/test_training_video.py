import pytest

from app.models.sop_document import SopLayer
from app.services.sop_document import create_sop_document
from app.services.training_video import (
    create_training_video,
    download_training_video_content,
)


async def _make_sop(db_session):
    sop = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M14",
        title="Onboarding",
        created_by="trainer-1",
    )
    await db_session.commit()
    return sop


@pytest.mark.asyncio
async def test_create_with_video_url_only(db_session) -> None:
    sop = await _make_sop(db_session)

    video = await create_training_video(
        db_session,
        sop_document_id=sop.id,
        title="Intro to the Newsroom",
        uploaded_by="trainer-1",
        video_url="https://video.example.com/intro",
    )
    await db_session.commit()

    assert video.video_url == "https://video.example.com/intro"
    assert video.file_key is None


@pytest.mark.asyncio
async def test_create_with_uploaded_file_only(db_session) -> None:
    sop = await _make_sop(db_session)

    video = await create_training_video(
        db_session,
        sop_document_id=sop.id,
        title="Intro to the Newsroom",
        uploaded_by="trainer-1",
        file_name="intro.mp4",
        content_type="video/mp4",
        content=b"fake video bytes",
    )
    await db_session.commit()

    assert video.video_url is None
    assert video.file_key is not None

    content = await download_training_video_content(video)
    assert content == b"fake video bytes"


@pytest.mark.asyncio
async def test_create_without_url_or_file_raises(db_session) -> None:
    sop = await _make_sop(db_session)

    with pytest.raises(ValueError, match="video_url or an uploaded file"):
        await create_training_video(
            db_session, sop_document_id=sop.id, title="Bad", uploaded_by="trainer-1"
        )


@pytest.mark.asyncio
async def test_general_video_can_have_no_sop(db_session) -> None:
    video = await create_training_video(
        db_session,
        sop_document_id=None,
        title="General Onboarding",
        uploaded_by="trainer-1",
        video_url="https://video.example.com/general",
    )
    await db_session.commit()

    assert video.sop_document_id is None


@pytest.mark.asyncio
async def test_download_an_external_url_video_raises(db_session) -> None:
    sop = await _make_sop(db_session)
    video = await create_training_video(
        db_session,
        sop_document_id=sop.id,
        title="Intro",
        uploaded_by="trainer-1",
        video_url="https://video.example.com/intro",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="external URL"):
        await download_training_video_content(video)
