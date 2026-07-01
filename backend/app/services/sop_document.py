from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations import f3_files
from app.models.sop_document import LAYER_ORDER, SopDocument, SopLayer


def _object_key(layer: SopLayer, file_name: str) -> str:
    return f"sop-documents/{layer.value}/{uuid4()}_{file_name}"


async def get_sop_document(db: AsyncSession, sop_id: UUID) -> SopDocument | None:
    return await db.get(SopDocument, sop_id)


async def list_sop_documents(db: AsyncSession, *, parent_id: UUID | None) -> list[SopDocument]:
    """Children of a node (or top-level Category nodes, if parent_id is
    None) — only the latest version of each.
    """
    result = await db.execute(
        select(SopDocument)
        .where(SopDocument.parent_id == parent_id, SopDocument.is_latest.is_(True))
        .order_by(SopDocument.title)
    )
    return list(result.scalars().all())


async def _validate_layer_and_parent(
    db: AsyncSession, layer: SopLayer, parent_id: UUID | None
) -> None:
    """CLAUDE.md §4's hierarchy is Category -> Department -> Role -> Task —
    a node's layer must be exactly one level below its parent's, same
    sequential discipline as Script's stage order (POL-SIP-034), just for
    a tree instead of a line.
    """
    idx = LAYER_ORDER.index(layer)
    if idx == 0:
        if parent_id is not None:
            raise ValueError(f"{layer.value} is the root layer and cannot have a parent")
        return

    if parent_id is None:
        expected_parent_layer = LAYER_ORDER[idx - 1]
        raise ValueError(f"{layer.value} requires a {expected_parent_layer.value} parent")

    parent = await get_sop_document(db, parent_id)
    if parent is None:
        raise ValueError(f"Parent SOP document {parent_id} not found")

    expected_parent_layer = LAYER_ORDER[idx - 1]
    if parent.layer is not expected_parent_layer:
        raise ValueError(
            f"{layer.value} requires a {expected_parent_layer.value} parent, "
            f"but {parent_id} is {parent.layer.value}"
        )


async def create_sop_document(
    db: AsyncSession,
    *,
    layer: SopLayer,
    parent_id: UUID | None,
    module_ref: str,
    title: str,
    created_by: str,
    file_name: str | None = None,
    content_type: str | None = None,
    content: bytes | None = None,
) -> SopDocument:
    await _validate_layer_and_parent(db, layer, parent_id)

    file_key = None
    if content is not None:
        assert file_name is not None and content_type is not None
        file_key = await f3_files.upload_file(
            key=_object_key(layer, file_name), content=content, content_type=content_type
        )

    sop = SopDocument(
        layer=layer,
        parent_id=parent_id,
        module_ref=module_ref,
        title=title,
        version=1,
        file_key=file_key,
        file_name=file_name,
        content_type=content_type,
        supersedes_id=None,
        is_latest=True,
        published_at=None,
        created_by=created_by,
    )
    db.add(sop)
    await db.flush()
    await db.refresh(sop)
    return sop


async def update_sop_document(
    db: AsyncSession,
    sop: SopDocument,
    *,
    title: str | None = None,
    module_ref: str | None = None,
) -> SopDocument:
    if sop.published_at is not None:
        raise ValueError(
            f"SopDocument {sop.id} is published and immutable — create a new version instead"
        )

    if title is not None:
        sop.title = title
    if module_ref is not None:
        sop.module_ref = module_ref

    await db.flush()
    await db.refresh(sop)
    return sop


async def publish_sop_document(db: AsyncSession, sop: SopDocument) -> SopDocument:
    if sop.published_at is not None:
        raise ValueError(f"SopDocument {sop.id} is already published")

    sop.published_at = datetime.now(UTC)
    await db.flush()
    await db.refresh(sop)
    return sop


async def create_new_version(
    db: AsyncSession,
    existing: SopDocument,
    *,
    created_by: str,
    title: str | None = None,
    file_name: str | None = None,
    content_type: str | None = None,
    content: bytes | None = None,
) -> SopDocument:
    """A published SOP is immutable (CLAUDE.md §10) — this is the only way
    to change one after publishing. A draft should be edited directly via
    update_sop_document instead of versioned.
    """
    if existing.published_at is None:
        raise ValueError(
            f"SopDocument {existing.id} is still a draft — edit it directly "
            "instead of creating a new version"
        )
    if not existing.is_latest:
        raise ValueError(
            f"SopDocument {existing.id} is not the latest version "
            "(a newer version already exists) — fetch the latest one first"
        )

    new_file_name = file_name if content is not None else existing.file_name
    new_content_type = content_type if content is not None else existing.content_type
    file_key = existing.file_key
    if content is not None:
        assert new_file_name is not None and new_content_type is not None
        file_key = await f3_files.upload_file(
            key=_object_key(existing.layer, new_file_name),
            content=content,
            content_type=new_content_type,
        )

    new_version = SopDocument(
        layer=existing.layer,
        parent_id=existing.parent_id,
        module_ref=existing.module_ref,
        title=title or existing.title,
        version=existing.version + 1,
        file_key=file_key,
        file_name=new_file_name,
        content_type=new_content_type,
        supersedes_id=existing.id,
        is_latest=True,
        published_at=None,
        created_by=created_by,
    )
    existing.is_latest = False
    db.add(new_version)
    await db.flush()
    await db.refresh(new_version)
    return new_version


async def download_sop_document_content(sop: SopDocument) -> bytes:
    if sop.file_key is None:
        raise ValueError(f"SopDocument {sop.id} has no attached file")
    return await f3_files.download_file(key=sop.file_key)
