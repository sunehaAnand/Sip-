from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.rss_client import RssClient
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services.content_ingest import NormalizedItem, upsert_items


async def run_rss_ingest(
    db: AsyncSession, source: IntelligenceSource, client: RssClient | None = None
) -> int:
    """Pull entries from `source`'s RSS/Atom feed (source.url) and ingest them."""
    if source.type is not SourceType.RSS:
        raise ValueError(f"Source {source.id} is not an RSS source (type={source.type})")
    if not source.url:
        raise ValueError(f"Source {source.id} has no feed url configured")

    client = client or RssClient()
    entries = await client.fetch_entries(source.url)

    items = [
        NormalizedItem(
            external_id=entry.guid,
            title=entry.title,
            body=entry.summary,
            published_at=entry.published_at,
        )
        for entry in entries
    ]
    return await upsert_items(db, source, items)
