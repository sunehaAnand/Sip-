from datetime import datetime
from uuid import UUID

from sqlalchemy import Row, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.services.cursor import decode_cursor, encode_cursor

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


async def search_content_items(
    db: AsyncSession,
    *,
    q: str | None = None,
    category: str | None = None,
    topic: str | None = None,
    source_id: UUID | None = None,
    published_after: datetime | None = None,
    published_before: datetime | None = None,
    cursor: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> tuple[list[Row], str | None]:
    """Search/filter ContentItems with cursor pagination.

    Returns rows of (ContentItem, category, topic, keywords) — the latter
    three from a left join onto ContentTag, which may not exist yet for an
    item — plus an opaque cursor for the next page, or None if exhausted.
    """
    limit = min(max(limit, 1), MAX_LIMIT)

    stmt = select(
        ContentItem, ContentTag.category, ContentTag.topic, ContentTag.keywords
    ).outerjoin(ContentTag, ContentTag.item_id == ContentItem.id)

    if q:
        tsv = func.to_tsvector(
            "english", func.coalesce(ContentItem.title, "") + " " + ContentItem.body
        )
        stmt = stmt.where(tsv.op("@@")(func.plainto_tsquery("english", q)))
    if category:
        stmt = stmt.where(ContentTag.category == category)
    if topic:
        stmt = stmt.where(ContentTag.topic == topic)
    if source_id:
        stmt = stmt.where(ContentItem.source_id == source_id)
    if published_after:
        stmt = stmt.where(ContentItem.published_at >= published_after)
    if published_before:
        stmt = stmt.where(ContentItem.published_at <= published_before)
    if cursor:
        cursor_published_at, cursor_id = decode_cursor(cursor)
        stmt = stmt.where(
            tuple_(ContentItem.published_at, ContentItem.id) < (cursor_published_at, cursor_id)
        )

    stmt = stmt.order_by(ContentItem.published_at.desc(), ContentItem.id.desc()).limit(limit + 1)

    result = await db.execute(stmt)
    rows = list(result.all())

    has_more = len(rows) > limit
    rows = rows[:limit]

    next_cursor = None
    if has_more and rows:
        last_item = rows[-1][0]
        next_cursor = encode_cursor(last_item.published_at, last_item.id)

    return rows, next_cursor
