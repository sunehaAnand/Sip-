from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_tag import ContentTag
from app.schemas.content_tag import ContentTagUpsert


async def get_content_tag(db: AsyncSession, item_id: UUID) -> ContentTag | None:
    return await db.scalar(select(ContentTag).where(ContentTag.item_id == item_id))


async def upsert_content_tag(
    db: AsyncSession, item_id: UUID, payload: ContentTagUpsert
) -> ContentTag:
    """Create or replace the tag row for a ContentItem.

    No caller exists yet (the M02 tagging pipeline that populates this from
    F6 is a later ticket) — this is the data-model entry point for it.
    """
    tag = await get_content_tag(db, item_id)
    if tag is None:
        tag = ContentTag(item_id=item_id)
        db.add(tag)

    for field, value in payload.model_dump().items():
        setattr(tag, field, value)

    await db.flush()
    await db.refresh(tag)
    return tag
