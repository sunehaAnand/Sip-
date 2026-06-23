from datetime import datetime, timezone

import app.services.rss_adapter as rss_adapter_module
from app.integrations.rss_client import FeedEntry


class FakeRssClient:
    def __init__(self, entries: list[FeedEntry]) -> None:
        self._entries = entries

    async def fetch_entries(self, feed_url: str) -> list[FeedEntry]:
        return self._entries


def _make_source() -> dict:
    return {
        "name": "Test RSS Source",
        "type": "rss",
        "url": "https://example.com/feed.xml",
        "language": "en",
        "region": "national",
        "reliability_grade": "A",
        "active": True,
    }


def test_rss_ingestion_creates_items_and_dedupes_on_replay(client, monkeypatch) -> None:
    create_resp = client.post("/api/v1/intelligence-sources", json=_make_source())
    assert create_resp.status_code == 201
    source_id = create_resp.json()["id"]

    entries = [
        FeedEntry(
            guid="https://example.com/article-1",
            title="Article 1",
            summary="First article",
            published_at=datetime.now(timezone.utc),
        ),
        FeedEntry(
            guid="https://example.com/article-2",
            title="Article 2",
            summary="Second article",
            published_at=datetime.now(timezone.utc),
        ),
    ]
    fake_client = FakeRssClient(entries)
    monkeypatch.setattr(rss_adapter_module, "RssClient", lambda: fake_client)

    first_resp = client.post(f"/api/v1/ingestion/rss/{source_id}")
    assert first_resp.status_code == 200
    assert first_resp.json() == {"created": 2}

    second_resp = client.post(f"/api/v1/ingestion/rss/{source_id}")
    assert second_resp.status_code == 200
    assert second_resp.json() == {"created": 0}


def test_rss_ingestion_rejects_non_rss_source(client) -> None:
    payload = _make_source()
    payload["type"] = "x"
    create_resp = client.post("/api/v1/intelligence-sources", json=payload)
    source_id = create_resp.json()["id"]

    resp = client.post(f"/api/v1/ingestion/rss/{source_id}")
    assert resp.status_code == 400
