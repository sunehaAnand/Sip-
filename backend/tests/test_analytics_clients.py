import httpx
import pytest

from app.core.config import settings
from app.integrations.analytics_clients import AnalyticsClientError, fetch_metrics
from app.models.publish_target import Platform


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
        self.captured_path: str | None = None
        self.captured_headers: dict | None = None

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, *exc_info) -> None:
        return None

    async def get(self, path, *, headers) -> _FakeResponse:
        self.captured_path = path
        self.captured_headers = headers
        return _FakeResponse(self._payload)


@pytest.fixture(autouse=True)
def _configure_base_urls(monkeypatch):
    monkeypatch.setattr(
        settings,
        "analytics_platform_base_urls",
        {
            "youtube": "https://youtube.example.com",
            "x": "https://x.example.com",
            "instagram": "https://meta.example.com",
            "facebook": "https://meta.example.com",
            "linkedin": "https://linkedin.example.com",
            "spotify": "https://spotify.example.com",
        },
    )
    yield


@pytest.mark.asyncio
async def test_youtube_extractor_maps_statistics(monkeypatch) -> None:
    payload = {"items": [{"statistics": {"viewCount": "1500", "commentCount": "12"}}]}
    fake_client = _FakeAsyncClient(payload)
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    metrics = await fetch_metrics(Platform.YOUTUBE, external_ref="vid-1", credential="tok")

    assert metrics.reach == 1500
    assert metrics.comments == 12
    assert metrics.watch_time_pct == 0.0
    assert fake_client.captured_path == "/youtube/v3/videos/vid-1"
    assert fake_client.captured_headers is not None
    assert fake_client.captured_headers["Authorization"] == "Bearer tok"


@pytest.mark.asyncio
async def test_x_extractor_maps_public_metrics(monkeypatch) -> None:
    payload = {
        "data": {
            "public_metrics": {
                "impression_count": 4000,
                "retweet_count": 30,
                "reply_count": 5,
            }
        }
    }
    fake_client = _FakeAsyncClient(payload)
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    metrics = await fetch_metrics(Platform.X, external_ref="tweet-1", credential="tok")

    assert metrics.reach == 4000
    assert metrics.shares == 30
    assert metrics.comments == 5


@pytest.mark.asyncio
async def test_meta_extractor_shared_by_instagram_and_facebook(monkeypatch) -> None:
    payload = {
        "data": [
            {"name": "reach", "values": [{"value": 2000}]},
            {"name": "shares", "values": [{"value": 8}]},
            {"name": "comments", "values": [{"value": 3}]},
        ]
    }
    fake_client = _FakeAsyncClient(payload)
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    ig_metrics = await fetch_metrics(Platform.INSTAGRAM, external_ref="post-1", credential="tok")
    fb_metrics = await fetch_metrics(Platform.FACEBOOK, external_ref="post-1", credential="tok")

    for metrics in (ig_metrics, fb_metrics):
        assert metrics.reach == 2000
        assert metrics.shares == 8
        assert metrics.comments == 3


@pytest.mark.asyncio
async def test_linkedin_extractor_maps_share_statistics(monkeypatch) -> None:
    payload = {
        "elements": [
            {
                "totalShareStatistics": {
                    "impressionCount": 900,
                    "shareCount": 4,
                    "commentCount": 2,
                }
            }
        ]
    }
    fake_client = _FakeAsyncClient(payload)
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    metrics = await fetch_metrics(Platform.LINKEDIN, external_ref="share-1", credential="tok")

    assert metrics.reach == 900
    assert metrics.shares == 4
    assert metrics.comments == 2


@pytest.mark.asyncio
async def test_spotify_extractor_maps_plays_and_retention(monkeypatch) -> None:
    payload = {"plays": 500, "avg_listen_percentage": 62.5}
    fake_client = _FakeAsyncClient(payload)
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    metrics = await fetch_metrics(Platform.SPOTIFY, external_ref="ep-1", credential="tok")

    assert metrics.reach == 500
    assert metrics.retention_rate == 62.5


@pytest.mark.asyncio
async def test_unsupported_platform_raises_client_error() -> None:
    with pytest.raises(AnalyticsClientError, match="No analytics poller"):
        await fetch_metrics(Platform.TELEGRAM, external_ref="x", credential="tok")


@pytest.mark.asyncio
async def test_unconfigured_base_url_raises_client_error(monkeypatch) -> None:
    monkeypatch.setattr(settings, "analytics_platform_base_urls", {})

    with pytest.raises(AnalyticsClientError, match="No analytics base URL configured"):
        await fetch_metrics(Platform.YOUTUBE, external_ref="vid-1", credential="tok")


@pytest.mark.asyncio
async def test_http_error_raises_client_error(monkeypatch) -> None:
    class _RaisingClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc_info):
            return None

        async def get(self, *args, **kwargs):
            raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: _RaisingClient())

    with pytest.raises(AnalyticsClientError):
        await fetch_metrics(Platform.YOUTUBE, external_ref="vid-1", credential="tok")
