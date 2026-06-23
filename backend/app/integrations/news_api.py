from dataclasses import dataclass
from datetime import datetime

import httpx

from app.core.config import settings


@dataclass
class NewsArticle:
    url: str
    title: str | None
    description: str
    published_at: datetime


class NewsApiClient:
    """Thin wrapper over the NewsAPI.org /v2/everything endpoint."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self._api_key = api_key or settings.news_api_key
        self._base_url = base_url or settings.news_api_base_url

    async def search(self, query: str, page_size: int = 50) -> list[NewsArticle]:
        async with httpx.AsyncClient(base_url=self._base_url) as client:
            response = await client.get(
                "/everything",
                params={"q": query, "pageSize": page_size},
                headers={"X-Api-Key": self._api_key},
            )
            response.raise_for_status()
            payload = response.json()

        return [
            NewsArticle(
                url=a["url"],
                title=a.get("title"),
                description=a.get("description") or "",
                published_at=datetime.fromisoformat(a["publishedAt"]),
            )
            for a in payload.get("articles", [])
        ]
