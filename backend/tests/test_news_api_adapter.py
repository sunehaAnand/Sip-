from datetime import datetime, timezone

import app.services.news_api_adapter as news_api_adapter_module
from app.integrations.news_api import NewsArticle


class FakeNewsApiClient:
    def __init__(self, articles: list[NewsArticle]) -> None:
        self._articles = articles

    async def search(self, query: str, page_size: int = 50) -> list[NewsArticle]:
        return self._articles


def _make_source() -> dict:
    return {
        "name": "Test NewsAPI Source",
        "type": "news_api",
        "url": "politics",
        "language": "en",
        "region": "national",
        "reliability_grade": "A",
        "active": True,
    }


def test_news_api_ingestion_creates_items_and_dedupes_on_replay(client, monkeypatch) -> None:
    create_resp = client.post("/api/v1/intelligence-sources", json=_make_source())
    assert create_resp.status_code == 201
    source_id = create_resp.json()["id"]

    articles = [
        NewsArticle(
            url="https://example.com/news-1",
            title="News 1",
            description="First news item",
            published_at=datetime.now(timezone.utc),
        ),
        NewsArticle(
            url="https://example.com/news-2",
            title="News 2",
            description="Second news item",
            published_at=datetime.now(timezone.utc),
        ),
    ]
    fake_client = FakeNewsApiClient(articles)
    monkeypatch.setattr(news_api_adapter_module, "NewsApiClient", lambda: fake_client)

    first_resp = client.post(f"/api/v1/ingestion/news-api/{source_id}")
    assert first_resp.status_code == 200
    assert first_resp.json() == {"created": 2}

    second_resp = client.post(f"/api/v1/ingestion/news-api/{source_id}")
    assert second_resp.status_code == 200
    assert second_resp.json() == {"created": 0}


def test_news_api_ingestion_rejects_non_news_api_source(client) -> None:
    payload = _make_source()
    payload["type"] = "manual"
    create_resp = client.post("/api/v1/intelligence-sources", json=payload)
    source_id = create_resp.json()["id"]

    resp = client.post(f"/api/v1/ingestion/news-api/{source_id}")
    assert resp.status_code == 400
