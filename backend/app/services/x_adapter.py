from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.x_api import XApiClient
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services.content_ingest import NormalizedItem, upsert_items


async def run_x_ingest(
    db: AsyncSession, source: IntelligenceSource, client: XApiClient | None = None
) -> int:
    """Pull recent tweets for `source` and ingest them as ContentItems.

    `source.url` holds the X API search query for this source (e.g. a handle
    filter like "from:somehandle" or a keyword/hashtag query).
    """
    if source.type is not SourceType.X:
        raise ValueError(f"Source {source.id} is not an X source (type={source.type})")
    if not source.url:
        raise ValueError(f"Source {source.id} has no search query configured in url")

    client = client or XApiClient()
    tweets = await client.search_recent(source.url)

    items = [
        NormalizedItem(
            external_id=tweet.id,
            body=tweet.text,
            published_at=tweet.created_at,
            engagement_count=tweet.engagement_count,
        )
        for tweet in tweets
    ]
    return await upsert_items(db, source, items)
