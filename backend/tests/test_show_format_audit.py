from uuid import UUID

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry


def _payload(**overrides) -> dict:
    data = {
        "name": "Audited Format",
        "purpose": "Test purpose",
        "format_type": "interview",
        "ideal_duration_min": 10,
        "ideal_duration_max": 20,
        "guest_count_min": 1,
        "guest_count_max": 1,
        "best_for": "One-on-one deep dives",
        "segments": [{"name": "Intro", "duration_min": 2, "description": "Setup"}],
    }
    data.update(overrides)
    return data


async def _audit_entries(db_session, entity_id: UUID) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


@pytest.mark.asyncio
async def test_create_writes_audit_entry(async_client, db_session) -> None:
    resp = await async_client.post("/api/v1/show-formats", json=_payload())
    assert resp.status_code == 201
    format_id = resp.json()["id"]

    entries = await _audit_entries(db_session, format_id)
    assert len(entries) == 1
    assert entries[0].action == "show_format.created"
    assert entries[0].before is None
    assert entries[0].after["name"] == "Audited Format"


@pytest.mark.asyncio
async def test_update_writes_audit_entry_against_new_version(async_client, db_session) -> None:
    create_resp = await async_client.post("/api/v1/show-formats", json=_payload())
    v1_id = create_resp.json()["id"]

    patch_resp = await async_client.patch(
        f"/api/v1/show-formats/{v1_id}", json={"guest_count_max": 2}
    )
    v2_id = patch_resp.json()["id"]

    # Audit entry is keyed against the NEW version's id, not the old one.
    v2_entries = await _audit_entries(db_session, v2_id)
    assert len(v2_entries) == 1
    assert v2_entries[0].action == "show_format.updated"
    assert v2_entries[0].before["guest_count_max"] == 1
    assert v2_entries[0].after["guest_count_max"] == 2


@pytest.mark.asyncio
async def test_deactivate_writes_audit_entry(async_client, db_session) -> None:
    create_resp = await async_client.post("/api/v1/show-formats", json=_payload())
    format_id = create_resp.json()["id"]

    await async_client.delete(f"/api/v1/show-formats/{format_id}")

    entries = await _audit_entries(db_session, format_id)
    deactivate_entry = next(e for e in entries if e.action == "show_format.deactivated")
    assert deactivate_entry.before["active"] is True
    assert deactivate_entry.after is None
