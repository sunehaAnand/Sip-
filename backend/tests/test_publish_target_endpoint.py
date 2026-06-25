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


def _target_payload(**overrides) -> dict:
    data = {
        "name": f"Politikos Main YouTube {uuid4()}",
        "platform": "youtube",
        "account_identifier": f"UC{uuid4()}",
        "credential_vault_ref": "secretsmanager:sip/publish-targets/youtube-main",
    }
    data.update(overrides)
    return data


@pytest.mark.asyncio
async def test_distribution_lead_can_crud_publish_target(
    async_client, db_session, set_current_user
) -> None:
    set_current_user("dist-1", {"distribution_lead"})

    create_resp = await async_client.post("/api/v1/publish-targets", json=_target_payload())
    assert create_resp.status_code == 201
    target = create_resp.json()
    assert target["active"] is True

    list_resp = await async_client.get("/api/v1/publish-targets")
    assert any(t["id"] == target["id"] for t in list_resp.json())

    get_resp = await async_client.get(f"/api/v1/publish-targets/{target['id']}")
    assert get_resp.status_code == 200

    update_resp = await async_client.patch(
        f"/api/v1/publish-targets/{target['id']}", json={"active": False}
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["active"] is False

    delete_resp = await async_client.delete(f"/api/v1/publish-targets/{target['id']}")
    assert delete_resp.status_code == 204

    get_after_delete_resp = await async_client.get(f"/api/v1/publish-targets/{target['id']}")
    assert get_after_delete_resp.status_code == 404

    audit_entries = await _audit_entries_for(db_session, target["id"])
    assert [e.action for e in audit_entries] == [
        "publish_target.created",
        "publish_target.updated",
        "publish_target.deleted",
    ]


@pytest.mark.asyncio
async def test_duplicate_platform_account_returns_409(
    async_client, set_current_user
) -> None:
    set_current_user("dist-1", {"distribution_lead"})
    payload = _target_payload()

    first_resp = await async_client.post("/api/v1/publish-targets", json=payload)
    assert first_resp.status_code == 201

    second_resp = await async_client.post("/api/v1/publish-targets", json=payload)
    assert second_resp.status_code == 409


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access_publish_targets(
    async_client, set_current_user
) -> None:
    set_current_user("anchor-1", {"anchor"})
    resp = await async_client.get("/api/v1/publish-targets")
    assert resp.status_code == 403
