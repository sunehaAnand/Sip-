from datetime import UTC, datetime

import pytest

import app.services.brief_generation as brief_generation_module
from app.integrations.f6_ai import load_prompt
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat
from app.models.trend_score import TrendScore
from app.services.ai_confidence import MIN_CONFIDENCE_THRESHOLD, LowConfidenceError
from app.services.brief_generation import generate_show_brief_draft


def test_brief_generate_prompt_defines_expected_schemas() -> None:
    prompt = load_prompt("sip.brief_generate_v1")
    assert prompt["output_schema"]["required"] == [
        "title",
        "why_selected",
        "why_now",
        "why_important",
        "what_impact",
        "what_awareness",
        "audience_profile",
        "segments",
        "confidence",
    ]
    assert prompt["input_schema"]["required"] == [
        "topic",
        "category",
        "content_body",
        "trend_composite_score",
        "format",
        "angle",
    ]


async def _make_source(db_session) -> IntelligenceSource:
    source = IntelligenceSource(
        name="Brief Gen Test Source",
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


async def _make_item_and_tag(
    db_session, source: IntelligenceSource
) -> tuple[ContentItem, ContentTag]:
    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id="brief-gen-item",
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
    await db_session.flush()
    return item, tag


async def _make_format(db_session) -> ShowFormat:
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
    await db_session.flush()
    return show_format


_VALID_OUTPUT = {
    "title": "Tax Reform: What It Means For You",
    "why_selected": "High public interest",
    "why_now": "Announced this week",
    "why_important": "Affects every taxpayer",
    "what_impact": "Viewers understand new liability",
    "what_awareness": "Raises awareness of deadlines",
    "audience_profile": "Working professionals, 25-45",
    "segments": [
        {"name": "Intro", "duration_min": 3, "description": "Frame the reform"},
        {"name": "Panel Debate", "duration_min": 25, "description": "Discuss impact"},
        {"name": "Wrap-up", "duration_min": 4, "description": "Key takeaways"},
    ],
    "confidence": 82,
}


@pytest.mark.asyncio
async def test_generate_draft_requires_existing_trend_score(db_session) -> None:
    source = await _make_source(db_session)
    item, tag = await _make_item_and_tag(db_session, source)
    show_format = await _make_format(db_session)
    await db_session.commit()

    with pytest.raises(ValueError, match="no TrendScore"):
        await generate_show_brief_draft(db_session, item, tag, show_format, angle="My angle")


@pytest.mark.asyncio
async def test_generate_draft_matches_golden_output(db_session, monkeypatch) -> None:
    source = await _make_source(db_session)
    item, tag = await _make_item_and_tag(db_session, source)
    show_format = await _make_format(db_session)

    score = TrendScore(
        item_id=item.id,
        search_volume_score=60,
        x_engagement_score=50,
        news_frequency_score=55,
        public_impact_score=80,
        national_importance_score=80,
        composite_score=65,
        scored_at=datetime.now(UTC),
    )
    db_session.add(score)
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.brief_generate_v1"
        assert inputs["topic"] == "Tax Reform"
        assert inputs["trend_composite_score"] == 65
        assert inputs["angle"] == "How the new tax slabs hit the middle class"
        assert inputs["format"]["name"] == "Panel Discussion"
        return _VALID_OUTPUT

    monkeypatch.setattr(brief_generation_module, "ai_call", fake_ai_call)

    draft = await generate_show_brief_draft(
        db_session,
        item,
        tag,
        show_format,
        angle="How the new tax slabs hit the middle class",
    )

    assert draft["title"] == _VALID_OUTPUT["title"]
    assert draft["segments"] == _VALID_OUTPUT["segments"]
    assert draft["confidence"] == 82


@pytest.mark.asyncio
async def test_generate_draft_rejects_confidence_below_threshold(db_session, monkeypatch) -> None:
    source = await _make_source(db_session)
    item, tag = await _make_item_and_tag(db_session, source)
    show_format = await _make_format(db_session)

    score = TrendScore(
        item_id=item.id,
        search_volume_score=60,
        x_engagement_score=50,
        news_frequency_score=55,
        public_impact_score=80,
        national_importance_score=80,
        composite_score=65,
        scored_at=datetime.now(UTC),
    )
    db_session.add(score)
    await db_session.commit()

    low_confidence_output = {**_VALID_OUTPUT, "confidence": MIN_CONFIDENCE_THRESHOLD - 1}

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return low_confidence_output

    monkeypatch.setattr(brief_generation_module, "ai_call", fake_ai_call)

    with pytest.raises(LowConfidenceError):
        await generate_show_brief_draft(db_session, item, tag, show_format, angle="Some angle")
