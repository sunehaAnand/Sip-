import pytest

from app.models.sop_document import SopLayer
from app.services.sop_document import (
    create_new_version,
    create_sop_document,
    download_sop_document_content,
    publish_sop_document,
    update_sop_document,
)


@pytest.mark.asyncio
async def test_category_cannot_have_a_parent(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="cannot have a parent"):
        await create_sop_document(
            db_session,
            layer=SopLayer.CATEGORY,
            parent_id=category.id,
            module_ref="M07",
            title="Bad Category",
            created_by="trainer-1",
        )


@pytest.mark.asyncio
async def test_department_requires_a_category_parent(db_session) -> None:
    with pytest.raises(ValueError, match="requires a category parent"):
        await create_sop_document(
            db_session,
            layer=SopLayer.DEPARTMENT,
            parent_id=None,
            module_ref="M07",
            title="Production",
            created_by="trainer-1",
        )


@pytest.mark.asyncio
async def test_department_rejects_a_non_category_parent(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()
    department = await create_sop_document(
        db_session,
        layer=SopLayer.DEPARTMENT,
        parent_id=category.id,
        module_ref="M07",
        title="Production",
        created_by="trainer-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="requires a category parent"):
        await create_sop_document(
            db_session,
            layer=SopLayer.DEPARTMENT,
            parent_id=department.id,  # department, not category
            module_ref="M07",
            title="Bad Department",
            created_by="trainer-1",
        )


@pytest.mark.asyncio
async def test_full_chain_category_department_role_task(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()

    department = await create_sop_document(
        db_session,
        layer=SopLayer.DEPARTMENT,
        parent_id=category.id,
        module_ref="M07",
        title="Production",
        created_by="trainer-1",
    )
    await db_session.commit()

    role = await create_sop_document(
        db_session,
        layer=SopLayer.ROLE,
        parent_id=department.id,
        module_ref="M07",
        title="Production Manager",
        created_by="trainer-1",
    )
    await db_session.commit()

    task = await create_sop_document(
        db_session,
        layer=SopLayer.TASK,
        parent_id=role.id,
        module_ref="M07",
        title="Book equipment",
        created_by="trainer-1",
        file_name="booking.pdf",
        content_type="application/pdf",
        content=b"%PDF fake content",
    )
    await db_session.commit()

    assert task.layer is SopLayer.TASK
    assert task.parent_id == role.id
    assert task.version == 1
    assert task.published_at is None

    content = await download_sop_document_content(task)
    assert content == b"%PDF fake content"


@pytest.mark.asyncio
async def test_role_cannot_attach_directly_to_a_category(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="requires a department parent"):
        await create_sop_document(
            db_session,
            layer=SopLayer.ROLE,
            parent_id=category.id,
            module_ref="M07",
            title="Bad Role",
            created_by="trainer-1",
        )


@pytest.mark.asyncio
async def test_update_works_on_draft_but_not_published(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()

    updated = await update_sop_document(db_session, category, title="Pre-Production (renamed)")
    await db_session.commit()
    assert updated.title == "Pre-Production (renamed)"

    await publish_sop_document(db_session, category)
    await db_session.commit()

    with pytest.raises(ValueError, match="immutable"):
        await update_sop_document(db_session, category, title="Should fail")


@pytest.mark.asyncio
async def test_cannot_publish_twice(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()
    await publish_sop_document(db_session, category)
    await db_session.commit()

    with pytest.raises(ValueError, match="already published"):
        await publish_sop_document(db_session, category)


@pytest.mark.asyncio
async def test_cannot_version_a_draft(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="still a draft"):
        await create_new_version(db_session, category, created_by="trainer-1")


@pytest.mark.asyncio
async def test_new_version_supersedes_the_published_one(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()
    published = await publish_sop_document(db_session, category)
    await db_session.commit()

    new_version = await create_new_version(
        db_session, published, created_by="trainer-2", title="Pre-Production v2"
    )
    await db_session.commit()

    assert new_version.version == 2
    assert new_version.supersedes_id == published.id
    assert new_version.published_at is None
    assert new_version.is_latest is True
    assert published.is_latest is False


@pytest.mark.asyncio
async def test_cannot_version_a_stale_row(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()
    published = await publish_sop_document(db_session, category)
    await db_session.commit()
    await create_new_version(db_session, published, created_by="trainer-2")
    await db_session.commit()

    with pytest.raises(ValueError, match="not the latest version"):
        await create_new_version(db_session, published, created_by="trainer-2")


@pytest.mark.asyncio
async def test_download_without_a_file_raises(db_session) -> None:
    category = await create_sop_document(
        db_session,
        layer=SopLayer.CATEGORY,
        parent_id=None,
        module_ref="M07",
        title="Pre-Production",
        created_by="trainer-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="no attached file"):
        await download_sop_document_content(category)
