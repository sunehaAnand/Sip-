import json

import pytest

import app.integrations.f6_ai as f6_ai_module
from app.integrations.f6_ai import AIResponseValidationError, ai_call, load_prompt


def test_content_classify_prompt_defines_expected_schemas() -> None:
    prompt = load_prompt("sip.content_classify_v1")
    assert prompt["input_schema"]["required"] == ["content_body", "source_type", "keywords"]
    assert prompt["output_schema"]["required"] == ["category", "sentiment", "relevance_score"]


class _FakeResponse:
    def __init__(self, body: dict) -> None:
        self._body = body

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._body


class _FakeAsyncClient:
    def __init__(self, *, response_text: str) -> None:
        self._response_text = response_text

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, *exc_info) -> None:
        return None

    async def post(self, *args, **kwargs) -> _FakeResponse:
        return _FakeResponse({"content": [{"text": self._response_text}]})


@pytest.mark.asyncio
async def test_ai_call_rejects_malformed_output(monkeypatch) -> None:
    # missing relevance_score
    malformed = json.dumps({"category": "Politics", "sentiment": "neutral"})
    monkeypatch.setattr(
        f6_ai_module.httpx,
        "AsyncClient",
        lambda *a, **k: _FakeAsyncClient(response_text=malformed),
    )

    with pytest.raises(AIResponseValidationError):
        await ai_call(
            prompt_id="sip.content_classify_v1",
            inputs={"content_body": "x", "source_type": "rss", "keywords": []},
        )


@pytest.mark.asyncio
async def test_ai_call_rejects_invalid_sentiment_enum(monkeypatch) -> None:
    invalid = json.dumps({"category": "Politics", "sentiment": "furious", "relevance_score": 50})
    monkeypatch.setattr(
        f6_ai_module.httpx,
        "AsyncClient",
        lambda *a, **k: _FakeAsyncClient(response_text=invalid),
    )

    with pytest.raises(AIResponseValidationError):
        await ai_call(
            prompt_id="sip.content_classify_v1",
            inputs={"content_body": "x", "source_type": "rss", "keywords": []},
        )


@pytest.mark.asyncio
async def test_ai_call_returns_valid_output(monkeypatch) -> None:
    valid = json.dumps({"category": "Politics", "sentiment": "neutral", "relevance_score": 50})
    monkeypatch.setattr(
        f6_ai_module.httpx,
        "AsyncClient",
        lambda *a, **k: _FakeAsyncClient(response_text=valid),
    )

    output = await ai_call(
        prompt_id="sip.content_classify_v1",
        inputs={"content_body": "x", "source_type": "rss", "keywords": []},
    )
    assert output == {"category": "Politics", "sentiment": "neutral", "relevance_score": 50}
