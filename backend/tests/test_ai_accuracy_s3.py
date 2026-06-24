"""POL-SIP-024: M03/M04 AI feature accuracy tests.

Sample-input/expected-output golden cases, confidence threshold
enforcement, and audit log checks for the Sprint 3 AI features:
trend signal enhancement (POL-SIP-019) and format selection
(POL-SIP-021).
"""
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import select

import app.services.format_selection as format_selection_module
import app.services.trend_signal as trend_signal_module
from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat
from app.models.trend_score import TrendScore
from app.services.ai_confidence import MIN_CONFIDENCE_THRESHOLD, LowConfidenceError
from app.services.format_selection import suggest_format
from app.services.trend_signal import enhance_trend_score

# ---------------------------------------------------------------------------
# M03: trend signal enhancement
# ---------------------------------------------------------------------------

_TREND_GOLDEN_CASES = [
    {
        "body": "Government declares state of emergency amid unfolding crisis.",
        "topic": "Emergency Declaration",
        "category": "Politics",
        "ai_output": {
            "educational_value_score": 40,
            "longevity_type": "1-day",
            "contextual_boost": 20,
            "is_breaking_news": True,
            "confidence": 90,
        },
    },
    {
        "body": "A retrospective on how monetary policy has evolved over fifty years.",
        "topic": "Monetary Policy History",
        "category": "Economics",
        "ai_output": {
            "educational_value_score": 85,
            "longevity_type": "evergreen",
            "contextual_boost": -5,
            "is_breaking_news": False,
            "confidence": 88,
        },
    },
]


async def _make_source(db_session) -> IntelligenceSource:
    source = IntelligenceSource(
        name="AI Accuracy Test Source",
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


async def _make_item_tag_and_score(
    db_session, source: IntelligenceSource, *, body: str, topic: str, category: str
) -> tuple[ContentItem, ContentTag, TrendScore]:
    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id=f"accuracy-{topic}",
        body=body,
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)
    await db_session.flush()

    tag = ContentTag(
        item_id=item.id,
        topic=topic,
        category=category,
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
        public_impact_score=70,
        national_importance_score=70,
        composite_score=60,
        scored_at=now,
    )
    db_session.add(score)
    await db_session.commit()
    return item, tag, score


async def _audit_entries_for(db_session, entity_id: UUID) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry).where(AuditLogEntry.entity_id == str(entity_id))
    )
    return list(result.scalars().all())


@pytest.mark.asyncio
@pytest.mark.parametrize("case", _TREND_GOLDEN_CASES)
async def test_trend_signal_matches_golden_output(db_session, monkeypatch, case) -> None:
    source = await _make_source(db_session)
    item, tag, _ = await _make_item_tag_and_score(
        db_session, source, body=case["body"], topic=case["topic"], category=case["category"]
    )

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert inputs["topic"] == case["topic"]
        return case["ai_output"]

    monkeypatch.setattr(trend_signal_module, "ai_call", fake_ai_call)

    updated = await enhance_trend_score(db_session, item, tag)
    await db_session.commit()

    expected = case["ai_output"]
    assert updated.educational_value_score == expected["educational_value_score"]
    assert updated.longevity_type == expected["longevity_type"]
    assert updated.contextual_boost == expected["contextual_boost"]
    assert updated.is_breaking_news == expected["is_breaking_news"]
    assert updated.confidence == expected["confidence"]


@pytest.mark.asyncio
async def test_trend_signal_rejects_confidence_below_threshold(db_session, monkeypatch) -> None:
    source = await _make_source(db_session)
    item, tag, _ = await _make_item_tag_and_score(
        db_session, source, body="Minor local event.", topic="Local Event", category="General"
    )

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "educational_value_score": 30,
            "longevity_type": "1-day",
            "contextual_boost": 10,
            "is_breaking_news": False,
            "confidence": MIN_CONFIDENCE_THRESHOLD - 1,
        }

    monkeypatch.setattr(trend_signal_module, "ai_call", fake_ai_call)

    with pytest.raises(LowConfidenceError):
        await enhance_trend_score(db_session, item, tag)

    # Rejected signal must not have mutated the score at all.
    await db_session.refresh(item)
    refreshed_score = await db_session.scalar(
        select(TrendScore).where(TrendScore.item_id == item.id)
    )
    assert refreshed_score.educational_value_score is None
    assert refreshed_score.composite_score == 60  # unchanged deterministic baseline


@pytest.mark.asyncio
async def test_trend_signal_accepts_confidence_at_exact_threshold(db_session, monkeypatch) -> None:
    source = await _make_source(db_session)
    item, tag, _ = await _make_item_tag_and_score(
        db_session, source, body="Borderline confidence case.", topic="Threshold Case",
        category="General",
    )

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "educational_value_score": 50,
            "longevity_type": "1-week",
            "contextual_boost": 0,
            "is_breaking_news": False,
            "confidence": MIN_CONFIDENCE_THRESHOLD,
        }

    monkeypatch.setattr(trend_signal_module, "ai_call", fake_ai_call)

    updated = await enhance_trend_score(db_session, item, tag)
    assert updated.confidence == MIN_CONFIDENCE_THRESHOLD


@pytest.mark.asyncio
async def test_trend_signal_endpoint_audit_entry_matches_response(
    async_client, db_session, monkeypatch
) -> None:
    source = await _make_source(db_session)
    item, _, _ = await _make_item_tag_and_score(
        db_session, source, body="Audit check body.", topic="Audit Check Topic",
        category="Politics",
    )

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "educational_value_score": 72,
            "longevity_type": "1-week",
            "contextual_boost": 5,
            "is_breaking_news": False,
            "confidence": 77,
        }

    monkeypatch.setattr(trend_signal_module, "ai_call", fake_ai_call)

    resp = await async_client.post(f"/api/v1/content-items/{item.id}/trend-signal")
    assert resp.status_code == 200
    body = resp.json()

    entries = await _audit_entries_for(db_session, item.id)
    entry = next(e for e in entries if e.action == "content_item.trend_signal_enhanced")
    assert entry.after["educational_value_score"] == body["educational_value_score"] == 72
    assert entry.after["confidence"] == body["confidence"] == 77
    assert entry.after["composite_score"] == body["composite_score"]


# ---------------------------------------------------------------------------
# M04: format selection
# ---------------------------------------------------------------------------

_FORMAT_GOLDEN_CASES = [
    {
        "topic": "Election Reform Debate",
        "category": "Politics",
        "target_audience": "general",
        "ai_output_fn": lambda fmt_id: {
            "recommended_format_id": fmt_id,
            "justification": "Multiple viewpoints needed for a contested policy topic",
            "confidence": 88,
        },
    },
]


async def _make_active_format(db_session, **overrides) -> ShowFormat:
    data = {
        "name": "Panel Discussion",
        "purpose": "Multi-guest debate",
        "format_type": "panel_discussion",
        "ideal_duration_min": 20,
        "ideal_duration_max": 35,
        "guest_count_min": 3,
        "guest_count_max": 5,
        "best_for": "Controversial topics",
        "segments": [{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        "version": 1,
        "active": True,
    }
    data.update(overrides)
    show_format = ShowFormat(**data)
    db_session.add(show_format)
    await db_session.flush()
    return show_format


@pytest.mark.asyncio
@pytest.mark.parametrize("case", _FORMAT_GOLDEN_CASES)
async def test_format_selection_matches_golden_output(db_session, monkeypatch, case) -> None:
    fmt = await _make_active_format(db_session)
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return case["ai_output_fn"](str(fmt.id))

    monkeypatch.setattr(format_selection_module, "ai_call", fake_ai_call)

    recommended, justification, confidence = await suggest_format(
        db_session,
        topic=case["topic"],
        category=case["category"],
        target_audience=case["target_audience"],
    )

    expected = case["ai_output_fn"](str(fmt.id))
    assert recommended.id == fmt.id
    assert justification == expected["justification"]
    assert confidence == expected["confidence"]


@pytest.mark.asyncio
async def test_format_selection_rejects_confidence_below_threshold(db_session, monkeypatch) -> None:
    fmt = await _make_active_format(db_session, name="Low Confidence Format")
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "recommended_format_id": str(fmt.id),
            "justification": "Weak signal",
            "confidence": MIN_CONFIDENCE_THRESHOLD - 1,
        }

    monkeypatch.setattr(format_selection_module, "ai_call", fake_ai_call)

    with pytest.raises(LowConfidenceError):
        await suggest_format(
            db_session, topic="Vague Topic", category="General", target_audience="general"
        )
