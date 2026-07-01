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


async def _make_sop(async_client, set_current_user) -> str:
    set_current_user("trainer-1", {"trainer"})
    resp = await async_client.post(
        "/api/v1/sops",
        data={"layer": "category", "module_ref": "M14", "title": f"Onboarding {uuid4()}"},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_full_checklist_progress_lifecycle(
    async_client, db_session, set_current_user
) -> None:
    sop_id = await _make_sop(async_client, set_current_user)

    set_current_user("trainer-1", {"trainer"})
    create_resp = await async_client.post(
        f"/api/v1/sops/{sop_id}/checklists",
        json={"title": "New Hire Checklist", "items": ["Read SOP", "Watch video"]},
    )
    assert create_resp.status_code == 201
    checklist_id = create_resp.json()["id"]

    # any authenticated role can track their own progress
    set_current_user("anchor-1", {"anchor"})
    missing_resp = await async_client.get(f"/api/v1/checklists/{checklist_id}/progress")
    assert missing_resp.status_code == 404

    complete_resp = await async_client.post(
        f"/api/v1/checklists/{checklist_id}/items/0/complete"
    )
    assert complete_resp.status_code == 200
    assert complete_resp.json()["completed_items"] == [0]
    assert complete_resp.json()["completed_at"] is None

    complete_resp_2 = await async_client.post(
        f"/api/v1/checklists/{checklist_id}/items/1/complete"
    )
    assert complete_resp_2.status_code == 200
    assert complete_resp_2.json()["completed_at"] is not None

    progress_resp = await async_client.get(f"/api/v1/checklists/{checklist_id}/progress")
    assert progress_resp.status_code == 200
    assert progress_resp.json()["completed_items"] == [0, 1]

    incomplete_resp = await async_client.post(
        f"/api/v1/checklists/{checklist_id}/items/0/incomplete"
    )
    assert incomplete_resp.status_code == 200
    assert incomplete_resp.json()["completed_items"] == [1]
    assert incomplete_resp.json()["completed_at"] is None

    audit_entries = await _audit_entries_for(db_session, checklist_id)
    assert [e.action for e in audit_entries] == ["checklist.created"]


@pytest.mark.asyncio
async def test_invalid_item_index_returns_422(
    async_client, db_session, set_current_user
) -> None:
    sop_id = await _make_sop(async_client, set_current_user)
    set_current_user("trainer-1", {"trainer"})
    create_resp = await async_client.post(
        f"/api/v1/sops/{sop_id}/checklists",
        json={"title": "New Hire Checklist", "items": ["Read SOP"]},
    )
    checklist_id = create_resp.json()["id"]

    resp = await async_client.post(f"/api/v1/checklists/{checklist_id}/items/9/complete")
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_only_trainer_can_create_a_checklist(
    async_client, db_session, set_current_user
) -> None:
    sop_id = await _make_sop(async_client, set_current_user)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.post(
        f"/api/v1/sops/{sop_id}/checklists",
        json={"title": "New Hire Checklist", "items": ["Read SOP"]},
    )
    assert resp.status_code == 403
