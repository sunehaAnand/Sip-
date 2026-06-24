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


def _payload(**overrides) -> dict:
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


@pytest.mark.asyncio
async def test_guest_manager_can_create_list_get_update_delete(
    async_client, db_session, set_current_user
) -> None:
    set_current_user("gm-1", {"guest_manager"})

    create_resp = await async_client.post("/api/v1/guests", json=_payload())
    assert create_resp.status_code == 201
    guest = create_resp.json()
    assert guest["on_camera_comfort"] == "high"

    list_resp = await async_client.get("/api/v1/guests")
    assert list_resp.status_code == 200
    assert any(g["id"] == guest["id"] for g in list_resp.json())

    get_resp = await async_client.get(f"/api/v1/guests/{guest['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["title"] == "Economist"

    update_resp = await async_client.patch(
        f"/api/v1/guests/{guest['id']}", json={"title": "Senior Economist"}
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["title"] == "Senior Economist"
    assert update_resp.json()["name"] == guest["name"]  # untouched field carries over

    delete_resp = await async_client.delete(f"/api/v1/guests/{guest['id']}")
    assert delete_resp.status_code == 204

    get_after_delete_resp = await async_client.get(f"/api/v1/guests/{guest['id']}")
    assert get_after_delete_resp.status_code == 404

    audit_entries = await _audit_entries_for(db_session, guest["id"])
    actions = [e.action for e in audit_entries]
    assert actions == ["guest_profile.created", "guest_profile.updated", "guest_profile.deleted"]


@pytest.mark.asyncio
async def test_content_lead_can_read_but_not_write(
    async_client, db_session, set_current_user
) -> None:
    set_current_user("gm-1", {"guest_manager"})
    create_resp = await async_client.post("/api/v1/guests", json=_payload())
    guest_id = create_resp.json()["id"]

    set_current_user("cl-1", {"content_lead"})
    read_resp = await async_client.get(f"/api/v1/guests/{guest_id}")
    assert read_resp.status_code == 200

    write_resp = await async_client.post("/api/v1/guests", json=_payload())
    assert write_resp.status_code == 403


@pytest.mark.asyncio
async def test_unrelated_role_cannot_read_or_write(async_client, set_current_user) -> None:
    set_current_user("anchor-1", {"anchor"})

    write_resp = await async_client.post("/api/v1/guests", json=_payload())
    assert write_resp.status_code == 403

    read_resp = await async_client.get("/api/v1/guests")
    assert read_resp.status_code == 403
