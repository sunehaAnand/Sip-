import httpx
import pytest

from app.core.config import settings
from app.integrations.publish_clients import PublishClientError, PublishTransientError, publish
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget


class _FakeResponse:
    def __init__(self, payload: dict, *, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            request = httpx.Request("POST", "https://example.com")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError("error", request=request, response=response)

    def json(self) -> dict:
        return self._payload


class _FakeAsyncClient:
    def __init__(self, response: _FakeResponse | None = None, *, raises: Exception | None = None):
        self._response = response
        self._raises = raises
        self.captured_path: str | None = None
        self.captured_json: dict | None = None
        self.captured_headers: dict | None = None

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, *exc_info) -> None:
        return None

    async def post(self, path, *, json, headers) -> _FakeResponse:
        self.captured_path = path
        self.captured_json = json
        self.captured_headers = headers
        if self._raises is not None:
            raise self._raises
        assert self._response is not None
        return self._response


def _target(platform: Platform, **overrides) -> PublishTarget:
    data = {
        "name": "Test Target",
        "platform": platform,
        "account_identifier": "acct-1",
        "credential_vault_ref": "secretsmanager:sip/x",
        "active": True,
    }
    data.update(overrides)
    return PublishTarget(**data)


def _job(**overrides) -> PublishJob:
    data = {
        "show_brief_id": "00000000-0000-0000-0000-000000000001",
        "publish_target_id": "00000000-0000-0000-0000-000000000002",
        "version_file_ref": "s3://sip-files/masters/ep1-master.mp4",
        "justification": "x",
        "status": PublishJobStatus.PUBLISHING,
    }
    data.update(overrides)
    return PublishJob(**data)


@pytest.fixture(autouse=True)
def _configure_base_urls(monkeypatch):
    monkeypatch.setattr(
        settings,
        "publish_platform_base_urls",
        {
            "youtube": "https://youtube.example.com",
            "telegram": "https://telegram.example.com",
            "instagram": "https://meta.example.com",
        },
    )
    yield


@pytest.mark.asyncio
async def test_publish_returns_external_ref_on_success(monkeypatch) -> None:
    fake_client = _FakeAsyncClient(_FakeResponse({"id": "yt-123"}))
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    target = _target(Platform.YOUTUBE)
    result = await publish(target, _job(), credential="tok")

    assert result.external_ref == "yt-123"
    assert fake_client.captured_path == "/youtube/v3/videos"
    assert fake_client.captured_headers["Authorization"] == "Bearer tok"


@pytest.mark.asyncio
async def test_telegram_payload_uses_chat_id_and_video_url(monkeypatch) -> None:
    fake_client = _FakeAsyncClient(_FakeResponse({"id": "tg-1"}))
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    target = _target(Platform.TELEGRAM, account_identifier="@politikos_channel")
    job = _job(version_file_ref="s3://x/master.mp4", justification="caption text")
    await publish(target, job, credential="tok")

    assert fake_client.captured_json == {
        "chat_id": "@politikos_channel",
        "video": "s3://x/master.mp4",
        "caption": "caption text",
    }


@pytest.mark.asyncio
async def test_instagram_uses_meta_payload_shape(monkeypatch) -> None:
    fake_client = _FakeAsyncClient(_FakeResponse({"id": "ig-1"}))
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    target = _target(Platform.INSTAGRAM)
    job = _job(version_file_ref="s3://x/master.mp4", justification="caption text")
    await publish(target, job, credential="tok")

    assert fake_client.captured_json == {
        "file_url": "s3://x/master.mp4",
        "description": "caption text",
    }


@pytest.mark.asyncio
async def test_unconfigured_platform_raises_client_error() -> None:
    target = _target(Platform.SPOTIFY)

    with pytest.raises(PublishClientError, match="No base URL configured"):
        await publish(target, _job(), credential="tok")


@pytest.mark.asyncio
async def test_4xx_response_raises_client_error_not_transient(monkeypatch) -> None:
    fake_client = _FakeAsyncClient(_FakeResponse({}, status_code=422))
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    with pytest.raises(PublishClientError):
        await publish(_target(Platform.YOUTUBE), _job(), credential="tok")


@pytest.mark.asyncio
async def test_5xx_response_raises_transient_error(monkeypatch) -> None:
    fake_client = _FakeAsyncClient(_FakeResponse({}, status_code=503))
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    with pytest.raises(PublishTransientError):
        await publish(_target(Platform.YOUTUBE), _job(), credential="tok")


@pytest.mark.asyncio
async def test_network_error_raises_transient_error(monkeypatch) -> None:
    fake_client = _FakeAsyncClient(raises=httpx.ConnectError("connection refused"))
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **k: fake_client)

    with pytest.raises(PublishTransientError):
        await publish(_target(Platform.YOUTUBE), _job(), credential="tok")
