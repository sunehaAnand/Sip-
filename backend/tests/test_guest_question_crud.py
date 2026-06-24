from uuid import uuid4

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry


async def _audit_entries_for(db_session, entity_id) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


def _guest_payload(**overrides) -> dict:
    data = {
        "name": f"Dr. Asha Rao {uuid4()}",
        "title": "Economist",
        "domain_expertise": ["taxation", "fiscal policy"],
        "social_presence": "50k followers on X",
        "previous_appearances": 0,
        "on_camera_comfort": "high",
        "language_preference": "English",
    }
    data.update(overrides)
    return data


async def _make_guest(async_client) -> str:
    resp = await async_client.post("/api/v1/guests", json=_guest_payload())
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_list_get_update_delete_question(
    async_client, db_session, set_current_user
) -> None:
    set_current_user("gm-1", {"guest_manager"})
    guest_id = await _make_guest(async_client)

    create_resp = await async_client.post(
        f"/api/v1/guests/{guest_id}/questions",
        json={
            "category": "core_topic",
            "text": "How will the new tax slabs affect middle-income earners?",
            "notes": "Tie back to her 2024 op-ed",
            "order_index": 1,
        },
    )
    assert create_resp.status_code == 201
    question = create_resp.json()
    assert question["guest_profile_id"] == guest_id
    assert question["created_by"] == "gm-1"

    list_resp = await async_client.get(f"/api/v1/guests/{guest_id}/questions")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    get_resp = await async_client.get(
        f"/api/v1/guests/{guest_id}/questions/{question['id']}"
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["category"] == "core_topic"

    update_resp = await async_client.patch(
        f"/api/v1/guests/{guest_id}/questions/{question['id']}",
        json={"text": "Updated: how will the new tax slabs affect middle-income earners?"},
    )
    assert update_resp.status_code == 200
    assert "Updated:" in update_resp.json()["text"]
    assert update_resp.json()["category"] == "core_topic"  # untouched field carries over

    delete_resp = await async_client.delete(
        f"/api/v1/guests/{guest_id}/questions/{question['id']}"
    )
    assert delete_resp.status_code == 204

    get_after_delete_resp = await async_client.get(
        f"/api/v1/guests/{guest_id}/questions/{question['id']}"
    )
    assert get_after_delete_resp.status_code == 404

    audit_entries = await _audit_entries_for(db_session, question["id"])
    actions = [e.action for e in audit_entries]
    assert actions == [
        "guest_question.created",
        "guest_question.updated",
        "guest_question.deleted",
    ]


@pytest.mark.asyncio
async def test_questions_ordered_by_category_then_order_index(
    async_client, set_current_user
) -> None:
    set_current_user("gm-1", {"guest_manager"})
    guest_id = await _make_guest(async_client)

    await async_client.post(
        f"/api/v1/guests/{guest_id}/questions",
        json={"category": "closing", "text": "closing q", "order_index": 0},
    )
    await async_client.post(
        f"/api/v1/guests/{guest_id}/questions",
        json={"category": "icebreaker", "text": "icebreaker q", "order_index": 0},
    )
    await async_client.post(
        f"/api/v1/guests/{guest_id}/questions",
        json={"category": "icebreaker", "text": "second icebreaker q", "order_index": 1},
    )

    list_resp = await async_client.get(f"/api/v1/guests/{guest_id}/questions")
    categories = [q["category"] for q in list_resp.json()]
    assert categories == ["icebreaker", "icebreaker", "closing"]


@pytest.mark.asyncio
async def test_question_for_unknown_guest_returns_404(async_client, set_current_user) -> None:
    set_current_user("gm-1", {"guest_manager"})
    resp = await async_client.get(f"/api/v1/guests/{uuid4()}/questions")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_question_id_from_a_different_guest_returns_404(
    async_client, set_current_user
) -> None:
    set_current_user("gm-1", {"guest_manager"})
    guest_a = await _make_guest(async_client)
    guest_b = await _make_guest(async_client)

    create_resp = await async_client.post(
        f"/api/v1/guests/{guest_a}/questions",
        json={"category": "background", "text": "a question for guest A"},
    )
    question_id = create_resp.json()["id"]

    cross_resp = await async_client.get(f"/api/v1/guests/{guest_b}/questions/{question_id}")
    assert cross_resp.status_code == 404


@pytest.mark.asyncio
async def test_content_lead_can_read_but_not_write_questions(
    async_client, set_current_user
) -> None:
    set_current_user("gm-1", {"guest_manager"})
    guest_id = await _make_guest(async_client)

    set_current_user("cl-1", {"content_lead"})
    read_resp = await async_client.get(f"/api/v1/guests/{guest_id}/questions")
    assert read_resp.status_code == 200

    write_resp = await async_client.post(
        f"/api/v1/guests/{guest_id}/questions",
        json={"category": "background", "text": "should be forbidden"},
    )
    assert write_resp.status_code == 403
