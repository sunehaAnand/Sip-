from datetime import datetime
from uuid import UUID

from sqlalchemy import Row, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_classification import ContentClassification
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services.cursor import decode_cursor, encode_cursor

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


def _enriched_item_select():
    # ContentTag (full taxonomy) has no populating pipeline yet — see
    # content_tag.py — so today `category` only ever comes from
    # ContentClassification (the sip.content_classify_v1 output). Coalescing
    # means this keeps working unchanged once the ContentTag pipeline ships
    # and starts taking precedence.
    category = func.coalesce(ContentTag.category, ContentClassification.category)
    return (
        select(
            ContentItem,
            category,
            ContentTag.topic,
            ContentTag.keywords,
            ContentClassification.sentiment,
            ContentClassification.relevance_score,
            IntelligenceSource.name,
            IntelligenceSource.type,
            IntelligenceSource.url,
        )
        .outerjoin(ContentTag, ContentTag.item_id == ContentItem.id)
        .outerjoin(
            ContentClassification,
            ContentClassification.content_item_id == ContentItem.id,
        )
        .join(IntelligenceSource, IntelligenceSource.id == ContentItem.source_id)
    )


async def get_enriched_content_item(db: AsyncSession, content_item_id: UUID) -> Row | None:
    """Same shape as one row of `search_content_items` — used to build a fresh
    ContentItemRead after a write (e.g. the manual override endpoint)."""
    stmt = _enriched_item_select().where(ContentItem.id == content_item_id)
    result = await db.execute(stmt)
    return result.first()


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

    Returns rows of (ContentItem, category, topic, keywords, sentiment,
    relevance_score, source_name, source_type, source_url) — category/topic/
    keywords from a left join onto ContentTag (may not exist yet for an
    item), sentiment/relevance_score from ContentClassification (may not
    exist until classified), and source_* denormalised from
    IntelligenceSource — plus an opaque cursor for the next page, or None if
    exhausted.
    """
    limit = min(max(limit, 1), MAX_LIMIT)

    stmt = _enriched_item_select()

    if q:
        tsv = func.to_tsvector(
            "english", func.coalesce(ContentItem.title, "") + " " + ContentItem.body
        )
        stmt = stmt.where(tsv.op("@@")(func.plainto_tsquery("english", q)))
    if category:
        stmt = stmt.where(
            func.coalesce(ContentTag.category, ContentClassification.category) == category
        )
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


async def search_content_items_balanced(
    db: AsyncSession,
    *,
    q: str | None = None,
    category: str | None = None,
    topic: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> list[Row]:
    """Same filters as `search_content_items`, but round-robins across source
    types instead of pure recency — so one high-volume/fresh type (e.g. RSS)
    can't crowd every other type out of the page. No cursor support: this is
    a fixed snapshot, not a paginated feed.
    """
    limit = min(max(limit, 1), MAX_LIMIT)

    per_type_rows: list[list[Row]] = []
    for source_type in SourceType:
        stmt = _enriched_item_select().where(IntelligenceSource.type == source_type)

        if q:
            tsv = func.to_tsvector(
                "english", func.coalesce(ContentItem.title, "") + " " + ContentItem.body
            )
            stmt = stmt.where(tsv.op("@@")(func.plainto_tsquery("english", q)))
        if category:
            stmt = stmt.where(
                func.coalesce(ContentTag.category, ContentClassification.category) == category
            )
        if topic:
            stmt = stmt.where(ContentTag.topic == topic)

        stmt = stmt.order_by(ContentItem.published_at.desc(), ContentItem.id.desc()).limit(limit)
        rows = list((await db.execute(stmt)).all())
        if rows:
            per_type_rows.append(rows)

    merged: list[Row] = []
    index = 0
    while len(merged) < limit and per_type_rows:
        for rows in list(per_type_rows):
            if index >= len(rows):
                per_type_rows.remove(rows)
                continue
            merged.append(rows[index])
            if len(merged) >= limit:
                break
        index += 1

    return merged[:limit]
