import pytest
from sqlalchemy import update

import app.services.format_selection as format_selection_module
from app.models.show_format import ShowFormat


def _payload(**overrides) -> dict:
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
    }
    data.update(overrides)
    return data


@pytest.mark.asyncio
async def test_suggest_endpoint_returns_recommended_format(
    async_client, db_session, monkeypatch
) -> None:
    create_resp = await async_client.post("/api/v1/show-formats", json=_payload())
    format_id = create_resp.json()["id"]

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "recommended_format_id": format_id,
            "justification": "Best fit for this debate topic",
            "confidence": 90,
        }

    monkeypatch.setattr(format_selection_module, "ai_call", fake_ai_call)

    resp = await async_client.post(
        "/api/v1/show-formats/suggest",
        json={"topic": "Budget", "category": "Politics", "target_audience": "general"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["format"]["id"] == format_id
    assert body["justification"] == "Best fit for this debate topic"
    assert body["confidence"] == 90


@pytest.mark.asyncio
async def test_suggest_endpoint_returns_409_when_no_active_formats(
    async_client, db_session
) -> None:
    await db_session.execute(update(ShowFormat).values(active=False))
    await db_session.commit()

    resp = await async_client.post(
        "/api/v1/show-formats/suggest",
        json={"topic": "Budget", "category": "Politics", "target_audience": "general"},
    )
    assert resp.status_code == 409
