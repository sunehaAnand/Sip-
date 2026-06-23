from datetime import UTC, datetime

import pytest

import app.services.content_classification as content_classification_module
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType

# Golden input/output pairs: pins the classification pipeline's field mapping
# so a refactor can't silently drift what gets persisted from F6's response.
_GOLDEN_CASES = [
    {
        "body": "Government announces sweeping new policy on renewable energy adoption nationwide.",
        "ai_output": {
            "category": "Energy Policy",
            "sentiment": "positive",
            "relevance_score": 82,
        },
    },
    {
        "body": "Opposition criticizes handling of the ongoing border dispute as talks stall.",
        "ai_output": {
            "category": "Foreign Affairs",
            "sentiment": "negative",
            "relevance_score": 67,
        },
    },
]


async def _make_source(db_session) -> IntelligenceSource:
    source = IntelligenceSource(
        name="Golden Test Source",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)
    return source


async def _make_content_item(
    db_session, source: IntelligenceSource, body: str, external_id: str
) -> ContentItem:
    item = ContentItem(
        source_id=source.id,
        external_id=external_id,
        title=None,
        body=body,
        published_at=datetime.now(UTC),
        ingested_at=datetime.now(UTC),
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


@pytest.mark.asyncio
async def test_classification_endpoint_matches_golden_ai_output(
    async_client, db_session, monkeypatch
) -> None:
    source = await _make_source(db_session)

    for index, case in enumerate(_GOLDEN_CASES):
        content_item = await _make_content_item(
            db_session, source, case["body"], external_id=f"golden-{index}"
        )

        async def fake_ai_call(
            *,
            prompt_id,
            inputs,
            priority="normal",
            correlation_id=None,
            _case=case,
            _item=content_item,
        ):
            assert prompt_id == "sip.content_classify_v1"
            assert inputs["content_body"] == _item.body
            assert inputs["source_type"] == "rss"
            return _case["ai_output"]

        monkeypatch.setattr(content_classification_module, "ai_call", fake_ai_call)

        resp = await async_client.post(f"/api/v1/content-items/{content_item.id}/classification")
        assert resp.status_code == 200
        body = resp.json()
        assert body["category"] == case["ai_output"]["category"]
        assert body["sentiment"] == case["ai_output"]["sentiment"]
        assert body["relevance_score"] == case["ai_output"]["relevance_score"]
        assert body["content_item_id"] == str(content_item.id)


@pytest.mark.asyncio
async def test_classification_is_idempotent_per_content_item(
    async_client, db_session, monkeypatch
) -> None:
    source = await _make_source(db_session)
    content_item = await _make_content_item(
        db_session, source, "Some breaking story body text here.", external_id="idempotent-1"
    )

    call_count = 0

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        nonlocal call_count
        call_count += 1
        return {"category": "General", "sentiment": "neutral", "relevance_score": 40 + call_count}

    monkeypatch.setattr(content_classification_module, "ai_call", fake_ai_call)

    first = await async_client.post(f"/api/v1/content-items/{content_item.id}/classification")
    second = await async_client.post(f"/api/v1/content-items/{content_item.id}/classification")

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert second.json()["relevance_score"] == 42


@pytest.mark.asyncio
async def test_classification_missing_content_item_returns_404(async_client) -> None:
    resp = await async_client.post(
        "/api/v1/content-items/00000000-0000-0000-0000-000000000000/classification"
    )
    assert resp.status_code == 404
