from dataclasses import dataclass
from datetime import UTC, datetime
from time import struct_time

import feedparser
import httpx


@dataclass
class FeedEntry:
    guid: str
    title: str | None
    summary: str
    published_at: datetime


def _to_datetime(parsed: struct_time | None) -> datetime:
    if parsed is None:
        return datetime.now(UTC)
    return datetime(*parsed[:6], tzinfo=UTC)


class RssClient:
    """Fetches and parses an RSS/Atom feed into normalized entries."""

    async def fetch_entries(self, feed_url: str) -> list[FeedEntry]:
        async with httpx.AsyncClient() as client:
            response = await client.get(feed_url)
            response.raise_for_status()
            content = response.content

        parsed = feedparser.parse(content)
        entries = []
        for entry in parsed.entries:
            guid = entry.get("id") or entry.get("link")
            if not guid:
                continue
            entries.append(
                FeedEntry(
                    guid=guid,
                    title=entry.get("title"),
                    summary=entry.get("summary", ""),
                    published_at=_to_datetime(entry.get("published_parsed")),
                )
            )
        return entries
