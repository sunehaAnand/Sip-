import httpx
import pytest

from app.integrations.x_api import XApiClient


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


class _FakeAsyncClient:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, *exc_info) -> None:
        return None

    async def get(self, *args, **kwargs) -> _FakeResponse:
        return _FakeResponse(self._payload)


@pytest.mark.asyncio
async def test_search_recent_sums_public_metrics_into_engagement_count(monkeypatch) -> None:
    payload = {
        "data": [
            {
                "id": "1",
                "text": "hello",
                "created_at": "2026-01-01T00:00:00.000Z",
                "public_metrics": {
                    "like_count": 10,
                    "retweet_count": 5,
                    "reply_count": 2,
                    "quote_count": 1,
                },
            }
        ]
    }
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda *a, **k: _FakeAsyncClient(payload)
    )

    tweets = await XApiClient(bearer_token="x").search_recent("query")
    assert len(tweets) == 1
    assert tweets[0].engagement_count == 18


@pytest.mark.asyncio
async def test_search_recent_defaults_engagement_to_zero_when_metrics_absent(monkeypatch) -> None:
    payload = {"data": [{"id": "1", "text": "hello", "created_at": "2026-01-01T00:00:00.000Z"}]}
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda *a, **k: _FakeAsyncClient(payload)
    )

    tweets = await XApiClient(bearer_token="x").search_recent("query")
    assert tweets[0].engagement_count == 0
