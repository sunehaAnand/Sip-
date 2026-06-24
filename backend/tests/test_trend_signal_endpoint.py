from datetime import UTC, datetime

import pytest
from sqlalchemy import select

import app.services.trend_signal as trend_signal_module
from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.trend_score import TrendScore


async def _seed_item_tag_and_score(db_session) -> tuple[IntelligenceSource, ContentItem]:
    source = IntelligenceSource(
        name="Trend Signal Endpoint Test Source",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id="endpoint-test-1",
        body="Breaking: major policy shift announced.",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)
    await db_session.flush()

    tag = ContentTag(
        item_id=item.id,
        topic="Policy Shift",
        category="Politics",
        keywords=["a", "b", "c", "d", "e"],
        sentiment="neutral",
        target_audience="general",
        complexity="intermediate",
        evergreen_score=5,
        show_suitability_score=50,
    )
    db_session.add(tag)

    score = TrendScore(
        item_id=item.id,
        search_volume_score=70,
        x_engagement_score=60,
        news_frequency_score=65,
        public_impact_score=85,
        national_importance_score=85,
        composite_score=70,
        scored_at=now,
    )
    db_session.add(score)
    await db_session.commit()
    return source, item


@pytest.mark.asyncio
async def test_trend_signal_endpoint_updates_score_and_writes_audit(
    async_client, db_session, monkeypatch
) -> None:
    _, item = await _seed_item_tag_and_score(db_session)

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "educational_value_score": 55,
            "longevity_type": "1-week",
            "contextual_boost": -10,
            "is_breaking_news": False,
            "confidence": 75,
        }

    monkeypatch.setattr(trend_signal_module, "ai_call", fake_ai_call)

    resp = await async_client.post(f"/api/v1/content-items/{item.id}/trend-signal")
    assert resp.status_code == 200
    body = resp.json()
    assert body["educational_value_score"] == 55
    assert body["longevity_type"] == "1-week"
    assert body["contextual_boost"] == -10
    assert body["is_breaking_news"] is False

    entries = await db_session.execute(
        select(AuditLogEntry).where(AuditLogEntry.entity_id == str(item.id))
    )
    audit_entry = next(
        e for e in entries.scalars().all() if e.action == "content_item.trend_signal_enhanced"
    )
    assert audit_entry.after["composite_score"] == body["composite_score"]


@pytest.mark.asyncio
async def test_trend_signal_endpoint_requires_existing_tag(async_client, db_session) -> None:
    source = IntelligenceSource(
        name="No Tag Source",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id="no-tag-item",
        body="untagged content",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)
    await db_session.commit()

    resp = await async_client.post(f"/api/v1/content-items/{item.id}/trend-signal")
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_trend_signal_endpoint_missing_content_item_returns_404(async_client) -> None:
    resp = await async_client.post(
        "/api/v1/content-items/00000000-0000-0000-0000-000000000000/trend-signal"
    )
    assert resp.status_code == 404
