from datetime import UTC, datetime

import pytest

import app.services.brief_generation as brief_generation_module
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat
from app.models.trend_score import TrendScore

_AI_OUTPUT = {
    "title": "Tax Reform: What It Means For You",
    "why_selected": "High public interest",
    "why_now": "Announced this week",
    "why_important": "Affects every taxpayer",
    "what_impact": "Viewers understand new liability",
    "what_awareness": "Raises awareness of deadlines",
    "audience_profile": "Working professionals, 25-45",
    "segments": [{"name": "Intro", "duration_min": 3, "description": "Frame the reform"}],
    "confidence": 82,
}


async def _seed(db_session) -> tuple[ContentItem, ShowFormat]:
    source = IntelligenceSource(
        name="Brief Gen Endpoint Test Source",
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
        external_id="brief-gen-endpoint-item",
        body="Government announces sweeping tax reform.",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)
    await db_session.flush()

    tag = ContentTag(
        item_id=item.id,
        topic="Tax Reform",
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
        search_volume_score=60,
        x_engagement_score=50,
        news_frequency_score=55,
        public_impact_score=80,
        national_importance_score=80,
        composite_score=65,
        scored_at=now,
    )
    db_session.add(score)

    show_format = ShowFormat(
        name="Panel Discussion",
        purpose="Multi-guest debate",
        format_type="panel_discussion",
        ideal_duration_min=20,
        ideal_duration_max=35,
        guest_count_min=3,
        guest_count_max=5,
        best_for="Controversial topics",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(show_format)
    await db_session.commit()
    return item, show_format


@pytest.mark.asyncio
async def test_draft_endpoint_returns_ai_output(async_client, db_session, monkeypatch) -> None:
    item, show_format = await _seed(db_session)

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return _AI_OUTPUT

    monkeypatch.setattr(brief_generation_module, "ai_call", fake_ai_call)

    resp = await async_client.post(
        "/api/v1/show-briefs/draft",
        json={
            "content_item_id": str(item.id),
            "format_id": str(show_format.id),
            "angle": "How the new tax slabs hit the middle class",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["title"] == _AI_OUTPUT["title"]
    assert body["segments"] == _AI_OUTPUT["segments"]
    assert body["confidence"] == 82


@pytest.mark.asyncio
async def test_draft_endpoint_requires_tag(async_client, db_session) -> None:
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
        external_id="no-tag-brief-item",
        body="untagged",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    show_format = ShowFormat(
        name="Interview",
        purpose="One-on-one",
        format_type="interview",
        ideal_duration_min=10,
        ideal_duration_max=20,
        guest_count_min=1,
        guest_count_max=1,
        best_for="Deep dives",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(show_format)
    await db_session.commit()

    resp = await async_client.post(
        "/api/v1/show-briefs/draft",
        json={
            "content_item_id": str(item.id),
            "format_id": str(show_format.id),
            "angle": "Some angle",
        },
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_draft_endpoint_missing_content_item_returns_404(async_client, db_session) -> None:
    show_format = ShowFormat(
        name="Interview 2",
        purpose="One-on-one",
        format_type="interview",
        ideal_duration_min=10,
        ideal_duration_max=20,
        guest_count_min=1,
        guest_count_max=1,
        best_for="Deep dives",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(show_format)
    await db_session.commit()

    resp = await async_client.post(
        "/api/v1/show-briefs/draft",
        json={
            "content_item_id": "00000000-0000-0000-0000-000000000000",
            "format_id": str(show_format.id),
            "angle": "Some angle",
        },
    )
    assert resp.status_code == 404
