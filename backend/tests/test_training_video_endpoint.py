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
async def test_trainer_can_create_video_with_url(
    async_client, db_session, set_current_user
) -> None:
    sop_id = await _make_sop(async_client, set_current_user)
    set_current_user("trainer-1", {"trainer"})

    resp = await async_client.post(
        f"/api/v1/sops/{sop_id}/training-videos",
        data={"title": "Intro to the Newsroom", "video_url": "https://video.example.com/intro"},
    )
    assert resp.status_code == 201
    assert resp.json()["video_url"] == "https://video.example.com/intro"

    audit_entries = await _audit_entries_for(db_session, resp.json()["id"])
    assert [e.action for e in audit_entries] == ["training_video.created"]


@pytest.mark.asyncio
async def test_upload_and_download_round_trips(
    async_client, db_session, set_current_user
) -> None:
    sop_id = await _make_sop(async_client, set_current_user)
    set_current_user("trainer-1", {"trainer"})

    create_resp = await async_client.post(
        f"/api/v1/sops/{sop_id}/training-videos",
        data={"title": "Intro"},
        files={"file": ("intro.mp4", b"fake video bytes", "video/mp4")},
    )
    assert create_resp.status_code == 201
    video_id = create_resp.json()["id"]

    set_current_user("anchor-1", {"anchor"})
    download_resp = await async_client.get(f"/api/v1/training-videos/{video_id}/download")
    assert download_resp.status_code == 200
    assert download_resp.content == b"fake video bytes"


@pytest.mark.asyncio
async def test_missing_url_and_file_returns_422(
    async_client, db_session, set_current_user
) -> None:
    sop_id = await _make_sop(async_client, set_current_user)
    set_current_user("trainer-1", {"trainer"})

    resp = await async_client.post(
        f"/api/v1/sops/{sop_id}/training-videos",
        data={"title": "Bad"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_only_trainer_can_create(async_client, db_session, set_current_user) -> None:
    sop_id = await _make_sop(async_client, set_current_user)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.post(
        f"/api/v1/sops/{sop_id}/training-videos",
        data={"title": "Bad", "video_url": "https://video.example.com/intro"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_anyone_can_list_videos_for_a_sop(
    async_client, db_session, set_current_user
) -> None:
    sop_id = await _make_sop(async_client, set_current_user)
    set_current_user("trainer-1", {"trainer"})
    await async_client.post(
        f"/api/v1/sops/{sop_id}/training-videos",
        data={"title": "Intro", "video_url": "https://video.example.com/intro"},
    )

    set_current_user("anchor-1", {"anchor"})
    resp = await async_client.get(f"/api/v1/sops/{sop_id}/training-videos")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
