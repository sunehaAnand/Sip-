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


@pytest.mark.asyncio
async def test_trainer_can_create_publish_and_version_a_sop(
    async_client, db_session, set_current_user
) -> None:
    set_current_user("trainer-1", {"trainer"})

    category_resp = await async_client.post(
        "/api/v1/sops",
        data={"layer": "category", "module_ref": "M07", "title": f"Pre-Production {uuid4()}"},
    )
    assert category_resp.status_code == 201
    category = category_resp.json()
    assert category["published_at"] is None

    list_resp = await async_client.get("/api/v1/sops", params={"parent_id": category["id"]})
    assert list_resp.status_code == 200
    assert list_resp.json() == []

    department_resp = await async_client.post(
        "/api/v1/sops",
        data={
            "layer": "department",
            "module_ref": "M07",
            "title": "Production",
            "parent_id": category["id"],
        },
    )
    assert department_resp.status_code == 201

    publish_resp = await async_client.post(f"/api/v1/sops/{category['id']}/publish")
    assert publish_resp.status_code == 200
    assert publish_resp.json()["published_at"] is not None

    retry_publish_resp = await async_client.post(f"/api/v1/sops/{category['id']}/publish")
    assert retry_publish_resp.status_code == 409

    patch_resp = await async_client.patch(
        f"/api/v1/sops/{category['id']}", json={"title": "Should fail"}
    )
    assert patch_resp.status_code == 409

    version_resp = await async_client.post(
        f"/api/v1/sops/{category['id']}/versions",
        data={"title": "Pre-Production v2"},
    )
    assert version_resp.status_code == 201
    assert version_resp.json()["version"] == 2
    assert version_resp.json()["supersedes_id"] == category["id"]

    audit_entries = await _audit_entries_for(db_session, category["id"])
    assert [e.action for e in audit_entries] == [
        "sop_document.created",
        "sop_document.published",
    ]


@pytest.mark.asyncio
async def test_invalid_hierarchy_returns_409(async_client, set_current_user) -> None:
    set_current_user("trainer-1", {"trainer"})

    resp = await async_client.post(
        "/api/v1/sops",
        data={"layer": "department", "module_ref": "M07", "title": "Orphan Department"},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_upload_and_download_pdf_round_trips(async_client, set_current_user) -> None:
    set_current_user("trainer-1", {"trainer"})

    create_resp = await async_client.post(
        "/api/v1/sops",
        data={"layer": "category", "module_ref": "M07", "title": f"Pre-Production {uuid4()}"},
        files={"file": ("sop.pdf", b"%PDF fake content", "application/pdf")},
    )
    assert create_resp.status_code == 201
    sop_id = create_resp.json()["id"]
    assert create_resp.json()["file_name"] == "sop.pdf"

    download_resp = await async_client.get(f"/api/v1/sops/{sop_id}/download")
    assert download_resp.status_code == 200
    assert download_resp.content == b"%PDF fake content"


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access(async_client, set_current_user) -> None:
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.get("/api/v1/sops")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_get_and_download_return_404_for_nonexistent_sop(
    async_client, set_current_user
) -> None:
    set_current_user("trainer-1", {"trainer"})

    get_resp = await async_client.get(f"/api/v1/sops/{uuid4()}")
    assert get_resp.status_code == 404

    download_resp = await async_client.get(f"/api/v1/sops/{uuid4()}/download")
    assert download_resp.status_code == 404
