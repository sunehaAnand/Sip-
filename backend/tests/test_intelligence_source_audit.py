from uuid import UUID

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry


def _payload() -> dict:
    return {
        "name": "Audited Source",
        "type": "rss",
        "url": "https://example.com/feed.xml",
        "language": "en",
        "region": "national",
        "reliability_grade": "A",
        "active": True,
    }


async def _audit_entries(db_session, entity_id: UUID) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


@pytest.mark.asyncio
async def test_create_writes_audit_entry_with_no_before(async_client, db_session) -> None:
    resp = await async_client.post("/api/v1/intelligence-sources", json=_payload())
    assert resp.status_code == 201
    source_id = resp.json()["id"]

    entries = await _audit_entries(db_session, source_id)
    assert len(entries) == 1
    entry = entries[0]
    assert entry.actor_sub == "test-user"
    assert entry.action == "intelligence_source.created"
    assert entry.entity_type == "IntelligenceSource"
    assert entry.before is None
    assert entry.after["name"] == "Audited Source"


@pytest.mark.asyncio
async def test_update_writes_audit_entry_with_before_and_after(async_client, db_session) -> None:
    create_resp = await async_client.post("/api/v1/intelligence-sources", json=_payload())
    source_id = create_resp.json()["id"]

    patch_resp = await async_client.patch(
        f"/api/v1/intelligence-sources/{source_id}", json={"active": False}
    )
    assert patch_resp.status_code == 200

    entries = await _audit_entries(db_session, source_id)
    assert len(entries) == 2
    update_entry = entries[1]
    assert update_entry.action == "intelligence_source.updated"
    assert update_entry.before["active"] is True
    assert update_entry.after["active"] is False


@pytest.mark.asyncio
async def test_delete_writes_audit_entry_with_no_after(async_client, db_session) -> None:
    create_resp = await async_client.post("/api/v1/intelligence-sources", json=_payload())
    source_id = create_resp.json()["id"]

    delete_resp = await async_client.delete(f"/api/v1/intelligence-sources/{source_id}")
    assert delete_resp.status_code == 204

    entries = await _audit_entries(db_session, source_id)
    assert len(entries) == 2
    delete_entry = entries[1]
    assert delete_entry.action == "intelligence_source.deleted"
    assert delete_entry.before["name"] == "Audited Source"
    assert delete_entry.after is None
