"""End-to-end QA coverage for the M01->M02 pipeline (POL-SIP-016):

ingestion (mocked external API) -> ContentItem persisted -> classification
(mocked F6) -> ContentClassification assigned -> both steps audited.
"""
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import select

import app.services.content_classification as content_classification_module
import app.services.x_adapter as x_adapter_module
from app.integrations.f5_audit import AuditLogEntry
from app.integrations.x_api import Tweet


async def _audit_entries_for(db_session, entity_id: UUID) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


class _FakeXApiClient:
    def __init__(self, tweets: list[Tweet]) -> None:
        self._tweets = tweets

    async def search_recent(self, query: str, max_results: int = 50) -> list[Tweet]:
        return self._tweets


@pytest.mark.asyncio
async def test_full_ingest_classify_audit_pipeline(async_client, db_session, monkeypatch) -> None:
    # 1. Create the source via the real API (exercises and audits source CRUD too).
    source_resp = await async_client.post(
        "/api/v1/intelligence-sources",
        json={
            "name": "Integration Test Source",
            "type": "x",
            "url": "from:politikos",
            "language": "en",
            "region": "national",
            "reliability_grade": "A",
            "active": True,
        },
    )
    assert source_resp.status_code == 201
    source_id = source_resp.json()["id"]

    # 2. Ingest: mock the external X API, never make a real network call.
    fake_client = _FakeXApiClient(
        [Tweet(id="t1", text="Renewable energy policy update", created_at=datetime.now(UTC))]
    )
    monkeypatch.setattr(x_adapter_module, "XApiClient", lambda: fake_client)

    ingest_resp = await async_client.post(f"/api/v1/ingestion/x/{source_id}")
    assert ingest_resp.status_code == 200
    assert ingest_resp.json() == {"created": 1}

    # ContentItem must actually be persisted, not just reported as created.
    search_resp = await async_client.get(
        "/api/v1/content-items", params={"source_id": source_id}
    )
    items = search_resp.json()["items"]
    assert len(items) == 1
    content_item_id = items[0]["id"]
    assert items[0]["body"] == "Renewable energy policy update"

    # Ingestion run must be audited against the source.
    ingestion_audit = await _audit_entries_for(db_session, UUID(source_id))
    assert any(e.action == "content_ingestion.x" for e in ingestion_audit)
    ingestion_entry = next(e for e in ingestion_audit if e.action == "content_ingestion.x")
    assert ingestion_entry.after == {"created_count": 1}

    # 3. Classify: mock F6, never call a real LLM.
    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.content_classify_v1"
        assert inputs["source_type"] == "x"
        return {"category": "Energy Policy", "sentiment": "positive", "relevance_score": 75}

    monkeypatch.setattr(content_classification_module, "ai_call", fake_ai_call)

    classify_resp = await async_client.post(
        f"/api/v1/content-items/{content_item_id}/classification"
    )
    assert classify_resp.status_code == 200
    classification = classify_resp.json()
    assert classification["category"] == "Energy Policy"
    assert classification["sentiment"] == "positive"
    assert classification["relevance_score"] == 75

    # Classification must also be audited, against the ContentItem this time.
    classification_audit = await _audit_entries_for(db_session, UUID(content_item_id))
    assert len(classification_audit) == 1
    entry = classification_audit[0]
    assert entry.action == "content_item.classified"
    assert entry.entity_type == "ContentItem"
    assert entry.after["category"] == "Energy Policy"
    assert entry.after["relevance_score"] == 75
