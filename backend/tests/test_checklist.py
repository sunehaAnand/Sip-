import pytest

from app.models.sop_document import SopLayer
from app.services.checklist import (
    InvalidItemIndexError,
    create_checklist,
    get_progress,
    set_item_completion,
)
from app.services.sop_document import create_sop_document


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
async def test_get_progress_is_none_before_any_completion(db_session) -> None:
    sop = await _make_sop(db_session)
    checklist = await create_checklist(
        db_session,
        sop_document_id=sop.id,
        title="New Hire Checklist",
        items=["Read SOP", "Watch video", "Sign off"],
        created_by="trainer-1",
    )
    await db_session.commit()

    progress = await get_progress(db_session, checklist.id, user_sub="trainee-1")
    assert progress is None


@pytest.mark.asyncio
async def test_completing_one_item_does_not_complete_the_checklist(db_session) -> None:
    sop = await _make_sop(db_session)
    checklist = await create_checklist(
        db_session,
        sop_document_id=sop.id,
        title="New Hire Checklist",
        items=["Read SOP", "Watch video", "Sign off"],
        created_by="trainer-1",
    )
    await db_session.commit()

    progress = await set_item_completion(
        db_session, checklist, user_sub="trainee-1", item_index=0, completed=True
    )
    await db_session.commit()

    assert progress.completed_items == [0]
    assert progress.completed_at is None


@pytest.mark.asyncio
async def test_completing_every_item_sets_completed_at(db_session) -> None:
    sop = await _make_sop(db_session)
    checklist = await create_checklist(
        db_session,
        sop_document_id=sop.id,
        title="New Hire Checklist",
        items=["Read SOP", "Watch video"],
        created_by="trainer-1",
    )
    await db_session.commit()

    for index in (0, 1):
        progress = await set_item_completion(
            db_session, checklist, user_sub="trainee-1", item_index=index, completed=True
        )
        await db_session.commit()

    assert progress.completed_items == [0, 1]
    assert progress.completed_at is not None


@pytest.mark.asyncio
async def test_uncompleting_an_item_clears_completed_at(db_session) -> None:
    sop = await _make_sop(db_session)
    checklist = await create_checklist(
        db_session,
        sop_document_id=sop.id,
        title="New Hire Checklist",
        items=["Read SOP", "Watch video"],
        created_by="trainer-1",
    )
    await db_session.commit()

    for index in (0, 1):
        await set_item_completion(
            db_session, checklist, user_sub="trainee-1", item_index=index, completed=True
        )
        await db_session.commit()

    progress = await set_item_completion(
        db_session, checklist, user_sub="trainee-1", item_index=0, completed=False
    )
    await db_session.commit()

    assert progress.completed_items == [1]
    assert progress.completed_at is None


@pytest.mark.asyncio
async def test_progress_is_tracked_independently_per_user(db_session) -> None:
    sop = await _make_sop(db_session)
    checklist = await create_checklist(
        db_session,
        sop_document_id=sop.id,
        title="New Hire Checklist",
        items=["Read SOP", "Watch video"],
        created_by="trainer-1",
    )
    await db_session.commit()

    await set_item_completion(
        db_session, checklist, user_sub="trainee-1", item_index=0, completed=True
    )
    await db_session.commit()

    trainee_2_progress = await get_progress(db_session, checklist.id, user_sub="trainee-2")
    assert trainee_2_progress is None


@pytest.mark.asyncio
async def test_invalid_item_index_raises(db_session) -> None:
    sop = await _make_sop(db_session)
    checklist = await create_checklist(
        db_session,
        sop_document_id=sop.id,
        title="New Hire Checklist",
        items=["Read SOP"],
        created_by="trainer-1",
    )
    await db_session.commit()

    with pytest.raises(InvalidItemIndexError):
        await set_item_completion(
            db_session, checklist, user_sub="trainee-1", item_index=5, completed=True
        )
