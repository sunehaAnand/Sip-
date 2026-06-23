from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource


@dataclass
class NormalizedItem:
    external_id: str
    body: str
    published_at: datetime
    title: str | None = None
    engagement_count: int = 0


async def upsert_items(
    db: AsyncSession, source: IntelligenceSource, items: list[NormalizedItem]
) -> int:
    """Insert normalized items for a source, skipping ones already ingested.

    Shared entry point for every source adapter (X, RSS, NewsAPI, ...) so dedup
    and persistence logic lives in one place regardless of where items came from.
    """
    if not items:
        return 0

    now = datetime.now(UTC)
    stmt = (
        pg_insert(ContentItem)
        .values(
            [
                {
                    "source_id": source.id,
                    "external_id": item.external_id,
                    "title": item.title,
                    "body": item.body,
                    "published_at": item.published_at,
                    "ingested_at": now,
                    "fact_check_status": "pending",
                    "engagement_count": item.engagement_count,
                }
                for item in items
            ]
        )
        .on_conflict_do_nothing(constraint="uq_content_item_source_external")
        .returning(ContentItem.id)
    )
    result = await db.execute(stmt)
    return len(result.fetchall())
