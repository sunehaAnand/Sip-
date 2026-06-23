from datetime import UTC, datetime

import pytest
from sqlalchemy import select

import app.services.x_adapter as x_adapter_module
from app.integrations.x_api import Tweet
from app.models.content_item import ContentItem


class FakeXApiClient:
    def __init__(self, tweets: list[Tweet]) -> None:
        self._tweets = tweets

    async def search_recent(self, query: str, max_results: int = 50) -> list[Tweet]:
        return self._tweets


def _make_source(client) -> dict:
    return {
        "name": "Test X Source",
        "type": "x",
        "url": "from:politikos",
        "language": "en",
        "region": "national",
        "reliability_grade": "A",
        "active": True,
    }


def test_x_ingestion_creates_items_and_dedupes_on_replay(client, monkeypatch) -> None:
    create_resp = client.post("/api/v1/intelligence-sources", json=_make_source(client))
    assert create_resp.status_code == 201
    source_id = create_resp.json()["id"]

    tweets = [
        Tweet(id="1", text="first tweet", created_at=datetime.now(UTC)),
        Tweet(id="2", text="second tweet", created_at=datetime.now(UTC)),
    ]
    fake_client = FakeXApiClient(tweets)
    monkeypatch.setattr(x_adapter_module, "XApiClient", lambda: fake_client)

    first_resp = client.post(f"/api/v1/ingestion/x/{source_id}")
    assert first_resp.status_code == 200
    assert first_resp.json() == {"created": 2}

    second_resp = client.post(f"/api/v1/ingestion/x/{source_id}")
    assert second_resp.status_code == 200
    assert second_resp.json() == {"created": 0}


def test_x_ingestion_rejects_non_x_source(client) -> None:
    payload = _make_source(client)
    payload["type"] = "rss"
    create_resp = client.post("/api/v1/intelligence-sources", json=payload)
    source_id = create_resp.json()["id"]

    resp = client.post(f"/api/v1/ingestion/x/{source_id}")
    assert resp.status_code == 400


def test_x_ingestion_missing_source_returns_404(client) -> None:
    resp = client.post("/api/v1/ingestion/x/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_x_ingestion_propagates_engagement_count(
    async_client, db_session, monkeypatch
) -> None:
    create_resp = await async_client.post(
        "/api/v1/intelligence-sources",
        json={
            "name": "Engagement Test Source",
            "type": "x",
            "url": "from:politikos",
            "language": "en",
            "region": "national",
            "reliability_grade": "A",
            "active": True,
        },
    )
    source_id = create_resp.json()["id"]

    tweet = Tweet(
        id="engaged-1", text="viral tweet", created_at=datetime.now(UTC), engagement_count=42
    )
    monkeypatch.setattr(x_adapter_module, "XApiClient", lambda: FakeXApiClient([tweet]))

    ingest_resp = await async_client.post(f"/api/v1/ingestion/x/{source_id}")
    assert ingest_resp.status_code == 200

    item = await db_session.scalar(
        select(ContentItem).where(ContentItem.external_id == "engaged-1")
    )
    assert item is not None
    assert item.engagement_count == 42
