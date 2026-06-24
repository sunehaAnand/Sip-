import pytest

import app.services.guest_recommendation as guest_recommendation_module
from app.integrations.f6_ai import AIResponseValidationError, load_prompt
from app.models.guest_profile import GuestProfile, OnCameraComfort
from app.services.ai_confidence import MIN_CONFIDENCE_THRESHOLD, LowConfidenceError
from app.services.guest_recommendation import NoGuestsAvailableError, recommend_guests


def test_guest_recommend_prompt_defines_expected_schemas() -> None:
    prompt = load_prompt("sip.guest_recommend_v1")
    assert prompt["output_schema"]["required"] == ["ranked_guests", "confidence"]
    assert prompt["input_schema"]["required"] == [
        "topic",
        "episode_number",
        "angle",
        "past_guest_ids",
        "available_guests",
    ]


async def _make_guest(db_session, **overrides) -> GuestProfile:
    data = {
        "name": "Dr. Asha Rao",
        "title": "Economist",
        "domain_expertise": ["taxation", "fiscal policy"],
        "social_presence": "50k followers on X",
        "previous_appearances": 3,
        "on_camera_comfort": OnCameraComfort.HIGH,
        "language_preference": "English",
    }
    data.update(overrides)
    guest = GuestProfile(**data)
    db_session.add(guest)
    await db_session.flush()
    return guest


@pytest.mark.asyncio
async def test_recommend_guests_raises_when_none_available(db_session) -> None:
    # No test-scoping field on this table — force a clean slate, same
    # reasoning as the show-format "no active formats" test.
    await db_session.execute(GuestProfile.__table__.delete())
    await db_session.commit()

    with pytest.raises(NoGuestsAvailableError):
        await recommend_guests(
            db_session, topic="Tax Reform", episode_number=10, angle="middle class impact"
        )


@pytest.mark.asyncio
async def test_recommend_guests_returns_ranked_real_guests(db_session, monkeypatch) -> None:
    # No test-scoping field on this table — force a clean slate before
    # asserting an exact count, same reasoning as the test above.
    await db_session.execute(GuestProfile.__table__.delete())
    await db_session.commit()

    guest_a = await _make_guest(db_session, name="Dr. Asha Rao")
    guest_b = await _make_guest(db_session, name="Mr. Vikram Singh", title="Policy Analyst")
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.guest_recommend_v1"
        assert len(inputs["available_guests"]) == 2
        return {
            "ranked_guests": [
                {
                    "guest_id": str(guest_a.id),
                    "match_score": 90,
                    "justification": "Top fiscal policy expert",
                },
                {
                    "guest_id": str(guest_b.id),
                    "match_score": 70,
                    "justification": "Strong policy background",
                },
            ],
            "confidence": 85,
        }

    monkeypatch.setattr(guest_recommendation_module, "ai_call", fake_ai_call)

    ranked, confidence = await recommend_guests(
        db_session, topic="Tax Reform", episode_number=10, angle="middle class impact"
    )

    assert confidence == 85
    assert ranked[0]["guest"].id == guest_a.id
    assert ranked[0]["match_score"] == 90
    assert ranked[1]["guest"].id == guest_b.id


@pytest.mark.asyncio
async def test_recommend_guests_rejects_invented_guest_id(db_session, monkeypatch) -> None:
    await _make_guest(db_session)
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "ranked_guests": [
                {
                    "guest_id": "00000000-0000-0000-0000-000000000000",
                    "match_score": 50,
                    "justification": "made up",
                }
            ],
            "confidence": 80,
        }

    monkeypatch.setattr(guest_recommendation_module, "ai_call", fake_ai_call)

    with pytest.raises(AIResponseValidationError, match="not among the available guests"):
        await recommend_guests(
            db_session, topic="Tax Reform", episode_number=10, angle="middle class impact"
        )


@pytest.mark.asyncio
async def test_recommend_guests_rejects_confidence_below_threshold(db_session, monkeypatch) -> None:
    guest = await _make_guest(db_session)
    await db_session.commit()

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "ranked_guests": [
                {"guest_id": str(guest.id), "match_score": 50, "justification": "weak signal"}
            ],
            "confidence": MIN_CONFIDENCE_THRESHOLD - 1,
        }

    monkeypatch.setattr(guest_recommendation_module, "ai_call", fake_ai_call)

    with pytest.raises(LowConfidenceError):
        await recommend_guests(
            db_session, topic="Tax Reform", episode_number=10, angle="middle class impact"
        )
