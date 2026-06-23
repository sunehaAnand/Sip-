from dataclasses import dataclass
from datetime import datetime

import httpx

from app.core.config import settings


@dataclass
class Tweet:
    id: str
    text: str
    created_at: datetime
    engagement_count: int = 0


class XApiClient:
    """Thin wrapper over the X (Twitter) API v2 recent-search endpoint."""

    def __init__(self, bearer_token: str | None = None, base_url: str | None = None) -> None:
        self._bearer_token = bearer_token or settings.x_api_bearer_token
        self._base_url = base_url or settings.x_api_base_url

    async def search_recent(self, query: str, max_results: int = 50) -> list[Tweet]:
        async with httpx.AsyncClient(base_url=self._base_url) as client:
            response = await client.get(
                "/tweets/search/recent",
                params={
                    "query": query,
                    "max_results": max_results,
                    "tweet.fields": "created_at,public_metrics",
                },
                headers={"Authorization": f"Bearer {self._bearer_token}"},
            )
            response.raise_for_status()
            payload = response.json()

        tweets = []
        for t in payload.get("data", []):
            metrics = t.get("public_metrics", {})
            engagement_count = sum(
                metrics.get(field, 0)
                for field in ("like_count", "retweet_count", "reply_count", "quote_count")
            )
            tweets.append(
                Tweet(
                    id=t["id"],
                    text=t["text"],
                    created_at=datetime.fromisoformat(t["created_at"]),
                    engagement_count=engagement_count,
                )
            )
        return tweets
