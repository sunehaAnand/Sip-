import pytest

import app.services.guest_recommendation as guest_recommendation_module
from app.models.guest_profile import GuestProfile, OnCameraComfort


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
    await db_session.commit()
    return guest


@pytest.mark.asyncio
async def test_recommend_endpoint_returns_ranked_guests(
    async_client, db_session, monkeypatch
) -> None:
    guest = await _make_guest(db_session)

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "ranked_guests": [
                {
                    "guest_id": str(guest.id),
                    "match_score": 90,
                    "justification": "Top fiscal policy expert",
                }
            ],
            "confidence": 85,
        }

    monkeypatch.setattr(guest_recommendation_module, "ai_call", fake_ai_call)

    resp = await async_client.post(
        "/api/v1/guests/recommend",
        json={"topic": "Tax Reform", "episode_number": 10, "angle": "middle class impact"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["confidence"] == 85
    assert body["ranked_guests"][0]["guest"]["id"] == str(guest.id)
    assert body["ranked_guests"][0]["match_score"] == 90


@pytest.mark.asyncio
async def test_recommend_endpoint_returns_409_when_no_guests(async_client, db_session) -> None:
    await db_session.execute(GuestProfile.__table__.delete())
    await db_session.commit()

    resp = await async_client.post(
        "/api/v1/guests/recommend",
        json={"topic": "Tax Reform", "episode_number": 10, "angle": "middle class impact"},
    )
    assert resp.status_code == 409
