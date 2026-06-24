from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations import f3_files
from app.models.research_doc import ResearchDoc


def _object_key(show_brief_id: UUID, file_name: str) -> str:
    return f"research-docs/{show_brief_id}/{uuid4()}_{file_name}"


async def get_research_doc(db: AsyncSession, doc_id: UUID) -> ResearchDoc | None:
    return await db.get(ResearchDoc, doc_id)


async def list_research_docs(db: AsyncSession, show_brief_id: UUID) -> list[ResearchDoc]:
    """Latest version of every research doc on a brief, newest first."""
    result = await db.execute(
        select(ResearchDoc)
        .where(ResearchDoc.show_brief_id == show_brief_id, ResearchDoc.is_latest.is_(True))
        .order_by(ResearchDoc.created_at.desc())
    )
    return list(result.scalars().all())


async def upload_research_doc(
    db: AsyncSession,
    *,
    show_brief_id: UUID,
    title: str,
    file_name: str,
    content_type: str,
    content: bytes,
    uploaded_by: str,
) -> ResearchDoc:
    key = await f3_files.upload_file(
        key=_object_key(show_brief_id, file_name), content=content, content_type=content_type
    )
    doc = ResearchDoc(
        show_brief_id=show_brief_id,
        title=title,
        file_key=key,
        file_name=file_name,
        content_type=content_type,
        version=1,
        supersedes_id=None,
        is_latest=True,
        uploaded_by=uploaded_by,
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)
    return doc


async def upload_new_version(
    db: AsyncSession,
    existing: ResearchDoc,
    *,
    file_name: str,
    content_type: str,
    content: bytes,
    uploaded_by: str,
) -> ResearchDoc:
    """Append a new version — never overwrite the existing row or its file
    (CLAUDE.md §10: version history is a legal requirement for published
    content, applied here the same way as the Script pipeline).
    """
    if not existing.is_latest:
        raise ValueError(
            f"ResearchDoc {existing.id} is not the latest version "
            "(a newer version already exists) — fetch the latest one first"
        )

    key = await f3_files.upload_file(
        key=_object_key(existing.show_brief_id, file_name),
        content=content,
        content_type=content_type,
    )
    new_doc = ResearchDoc(
        show_brief_id=existing.show_brief_id,
        title=existing.title,
        file_key=key,
        file_name=file_name,
        content_type=content_type,
        version=existing.version + 1,
        supersedes_id=existing.id,
        is_latest=True,
        uploaded_by=uploaded_by,
    )
    existing.is_latest = False
    db.add(new_doc)
    await db.flush()
    await db.refresh(new_doc)
    return new_doc


async def download_research_doc_content(doc: ResearchDoc) -> bytes:
    return await f3_files.download_file(key=doc.file_key)
