import uuid
from datetime import UTC, datetime

import pytest

import app.services.trend_signal as trend_signal_module
from app.integrations.f6_ai import load_prompt
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.trend_score import TrendScore
from app.services.trend_scoring import compute_composite_score
from app.services.trend_signal import enhance_trend_score


def test_trend_signal_prompt_defines_expected_schemas() -> None:
    prompt = load_prompt("sip.trend_signal_v1")
    assert prompt["output_schema"]["required"] == [
        "educational_value_score",
        "longevity_type",
        "contextual_boost",
        "is_breaking_news",
        "confidence",
    ]


async def _make_source(db_session) -> IntelligenceSource:
    source = IntelligenceSource(
        name="Trend Signal Test Source",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()
    return source


async def _make_item_with_tag(
    db_session, source: IntelligenceSource
) -> tuple[ContentItem, ContentTag]:
    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id=f"signal-{uuid.uuid4()}",
        body="Government unveils emergency relief package amid crisis.",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)
    await db_session.flush()

    tag = ContentTag(
        item_id=item.id,
        topic="Emergency Relief",
        category="Politics",
        keywords=["a", "b", "c", "d", "e"],
        sentiment="neutral",
        target_audience="general",
        complexity="intermediate",
        evergreen_score=5,
        show_suitability_score=50,
    )
    db_session.add(tag)
    await db_session.flush()
    return item, tag


@pytest.mark.asyncio
async def test_enhance_trend_score_requires_existing_trend_score(db_session) -> None:
    source = await _make_source(db_session)
    item, tag = await _make_item_with_tag(db_session, source)
    await db_session.commit()

    with pytest.raises(ValueError, match="no TrendScore"):
        await enhance_trend_score(db_session, item, tag)


@pytest.mark.asyncio
async def test_enhance_trend_score_applies_boost_and_fills_ai_fields(
    db_session, monkeypatch
) -> None:
    source = await _make_source(db_session)
    item, tag = await _make_item_with_tag(db_session, source)

    score = TrendScore(
        item_id=item.id,
        search_volume_score=60,
        x_engagement_score=40,
        news_frequency_score=50,
        public_impact_score=80,
        national_importance_score=80,
        composite_score=60,  # placeholder; will be recomputed
        scored_at=datetime.now(UTC),
    )
    db_session.add(score)
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.trend_signal_v1"
        assert inputs["topic"] == "Emergency Relief"
        return {
            "educational_value_score": 65,
            "longevity_type": "1-day",
            "contextual_boost": 15,
            "is_breaking_news": True,
            "confidence": 80,
        }

    monkeypatch.setattr(trend_signal_module, "ai_call", fake_ai_call)

    updated = await enhance_trend_score(db_session, item, tag)
    await db_session.commit()

    assert updated.educational_value_score == 65
    assert updated.longevity_type == "1-day"
    assert updated.contextual_boost == 15
    assert updated.is_breaking_news is True

    expected_base = compute_composite_score(
        search_volume=60, x_engagement=40, news_frequency=50,
        public_impact=80, national_importance=80,
    )
    assert updated.composite_score == min(100, expected_base + 15)


@pytest.mark.asyncio
async def test_enhance_trend_score_clamps_boosted_composite_to_100(
    db_session, monkeypatch
) -> None:
    source = await _make_source(db_session)
    item, tag = await _make_item_with_tag(db_session, source)

    score = TrendScore(
        item_id=item.id,
        search_volume_score=100,
        x_engagement_score=100,
        news_frequency_score=100,
        public_impact_score=100,
        national_importance_score=100,
        composite_score=100,
        scored_at=datetime.now(UTC),
    )
    db_session.add(score)
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "educational_value_score": 90,
            "longevity_type": "evergreen",
            "contextual_boost": 30,
            "is_breaking_news": False,
            "confidence": 95,
        }

    monkeypatch.setattr(trend_signal_module, "ai_call", fake_ai_call)

    updated = await enhance_trend_score(db_session, item, tag)
    await db_session.commit()

    assert updated.composite_score == 100  # clamped, not 130
