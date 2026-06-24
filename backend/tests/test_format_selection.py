import pytest
from sqlalchemy import update

import app.services.format_selection as format_selection_module
from app.integrations.f6_ai import AIResponseValidationError, load_prompt
from app.models.show_format import ShowFormat
from app.services.format_selection import NoActiveFormatsError, suggest_format


def test_format_select_prompt_defines_expected_schemas() -> None:
    prompt = load_prompt("sip.format_select_v1")
    assert prompt["output_schema"]["required"] == [
        "recommended_format_id",
        "justification",
        "confidence",
    ]
    assert prompt["input_schema"]["required"] == [
        "topic",
        "category",
        "target_audience",
        "available_formats",
    ]


async def _make_format(db_session, **overrides) -> ShowFormat:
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
async def test_suggest_format_raises_when_no_active_formats(db_session) -> None:
    # Other tests in this run may have left active ShowFormat rows behind
    # (no test-scoping field exists for this global table) — force a clean
    # slate so this assertion doesn't depend on test execution order.
    await db_session.execute(update(ShowFormat).values(active=False))
    await db_session.commit()

    with pytest.raises(NoActiveFormatsError):
        await suggest_format(
            db_session, topic="Budget", category="Politics", target_audience="general"
        )


@pytest.mark.asyncio
async def test_suggest_format_returns_matched_format(db_session, monkeypatch) -> None:
    # Clean slate, same reasoning as the no-active-formats test above.
    await db_session.execute(update(ShowFormat).values(active=False))
    fmt_a = await _make_format(db_session, name="Panel Discussion")
    await _make_format(db_session, name="Interview")
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.format_select_v1"
        assert len(inputs["available_formats"]) == 2
        return {
            "recommended_format_id": str(fmt_a.id),
            "justification": "Multiple viewpoints needed",
            "confidence": 85,
        }

    monkeypatch.setattr(format_selection_module, "ai_call", fake_ai_call)

    recommended, justification, confidence = await suggest_format(
        db_session, topic="Budget", category="Politics", target_audience="general"
    )

    assert recommended.id == fmt_a.id
    assert justification == "Multiple viewpoints needed"
    assert confidence == 85


@pytest.mark.asyncio
async def test_suggest_format_rejects_id_not_in_active_set(db_session, monkeypatch) -> None:
    await _make_format(db_session, name="Panel Discussion")
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "recommended_format_id": "00000000-0000-0000-0000-000000000000",
            "justification": "made up",
            "confidence": 50,
        }

    monkeypatch.setattr(format_selection_module, "ai_call", fake_ai_call)

    with pytest.raises(AIResponseValidationError, match="not among the active formats"):
        await suggest_format(
            db_session, topic="Budget", category="Politics", target_audience="general"
        )
