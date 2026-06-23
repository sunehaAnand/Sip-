from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.news_api import NewsApiClient
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services.content_ingest import NormalizedItem, upsert_items


async def run_news_api_ingest(
    db: AsyncSession, source: IntelligenceSource, client: NewsApiClient | None = None
) -> int:
    """Pull articles for `source`'s search query (source.url) and ingest them.

    `source.url` holds the NewsAPI query string for this source.
    """
    if source.type is not SourceType.NEWS_API:
        raise ValueError(f"Source {source.id} is not a NewsAPI source (type={source.type})")
    if not source.url:
        raise ValueError(f"Source {source.id} has no search query configured in url")

    client = client or NewsApiClient()
    articles = await client.search(source.url)

    items = [
        NormalizedItem(
            external_id=article.url,
            title=article.title,
            body=article.description,
            published_at=article.published_at,
        )
        for article in articles
    ]
    return await upsert_items(db, source, items)
