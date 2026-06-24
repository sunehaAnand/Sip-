import pytest

import app.integrations.f2_notifications as f2_module
from app.integrations.f2_notifications import send_email, send_whatsapp


class _FakeSesClient:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def send_email(self, **kwargs):
        self.calls.append(kwargs)


@pytest.mark.asyncio
async def test_send_email_calls_ses_with_expected_payload(monkeypatch) -> None:
    fake_client = _FakeSesClient()
    monkeypatch.setattr(f2_module, "_ses_client", lambda: fake_client)

    await send_email(to_email="lead@politikos.in", subject="Hello", body="World")

    assert len(fake_client.calls) == 1
    call = fake_client.calls[0]
    assert call["Destination"]["ToAddresses"] == ["lead@politikos.in"]
    assert call["Message"]["Subject"]["Data"] == "Hello"
    assert call["Message"]["Body"]["Text"]["Data"] == "World"


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


class _FakeAsyncClient:
    def __init__(self, *args, **kwargs) -> None:
        self.posted_json: dict | None = None

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, *exc_info) -> None:
        return None

    async def post(self, url, *, headers, json):
        self.posted_json = json
        return _FakeResponse({"status": "ok"})


@pytest.mark.asyncio
async def test_send_whatsapp_posts_expected_template_payload(monkeypatch) -> None:
    captured: dict = {}

    class CapturingClient(_FakeAsyncClient):
        async def post(self, url, *, headers, json):
            captured["url"] = url
            captured["headers"] = headers
            captured["json"] = json
            return _FakeResponse({"status": "ok"})

    monkeypatch.setattr(f2_module.httpx, "AsyncClient", lambda *a, **k: CapturingClient())

    await send_whatsapp(
        to_phone="+911234567890",
        template_id="brief_submitted_v1",
        template_params={"title": "Budget Battle", "stage": "content"},
    )

    payload = captured["json"]
    assert payload["payload"]["template"]["name"] == "brief_submitted_v1"
    assert payload["payload"]["template"]["to_and_components"][0]["to"] == ["+911234567890"]
