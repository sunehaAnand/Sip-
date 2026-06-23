from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_item import ContentItem


async def get_content_item(db: AsyncSession, content_item_id: UUID) -> ContentItem | None:
    return await db.get(ContentItem, content_item_id)
