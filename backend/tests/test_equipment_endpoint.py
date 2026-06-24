from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat


async def _audit_entries_for(db_session, entity_id) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Equipment Endpoint Test Source {uuid4()}",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id=f"equipment-endpoint-item-{uuid4()}",
        body="content body",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name=f"Panel {uuid4()}",
        purpose="Multi-guest debate",
        format_type="panel_discussion",
        ideal_duration_min=20,
        ideal_duration_max=35,
        guest_count_min=3,
        guest_count_max=5,
        best_for="Controversial topics",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(fmt)
    await db_session.flush()

    brief = ShowBrief(
        content_item_id=item.id,
        format_id=fmt.id,
        title="Tax Reform Brief",
        topic="Tax Reform",
        angle="Middle class impact",
        why_selected="x",
        why_now="x",
        why_important="x",
        what_impact="x",
        what_awareness="x",
        audience_profile="x",
        episode_number=1,
        status=ShowBriefStatus.DRAFT,
        created_by="test-user",
    )
    db_session.add(brief)
    await db_session.commit()
    return brief


def _item_payload(**overrides) -> dict:
    data = {
        "name": f"Camera {uuid4()}",
        "equipment_type": "camera",
        "serial_number": f"SN-{uuid4()}",
        "status": "available",
    }
    data.update(overrides)
    return data


@pytest.mark.asyncio
async def test_production_manager_can_crud_equipment_item(
    async_client, db_session, set_current_user
) -> None:
    set_current_user("pm-1", {"production_manager"})

    create_resp = await async_client.post("/api/v1/equipment", json=_item_payload())
    assert create_resp.status_code == 201
    item = create_resp.json()

    list_resp = await async_client.get("/api/v1/equipment")
    assert any(i["id"] == item["id"] for i in list_resp.json())

    update_resp = await async_client.patch(
        f"/api/v1/equipment/{item['id']}", json={"status": "in_repair"}
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["status"] == "in_repair"

    delete_resp = await async_client.delete(f"/api/v1/equipment/{item['id']}")
    assert delete_resp.status_code == 204

    get_after_delete_resp = await async_client.get(f"/api/v1/equipment/{item['id']}")
    assert get_after_delete_resp.status_code == 404

    audit_entries = await _audit_entries_for(db_session, item["id"])
    assert [e.action for e in audit_entries] == [
        "equipment_item.created",
        "equipment_item.updated",
        "equipment_item.deleted",
    ]


@pytest.mark.asyncio
async def test_booking_unavailable_item_returns_409(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})

    create_resp = await async_client.post(
        "/api/v1/equipment", json=_item_payload(status="retired")
    )
    item_id = create_resp.json()["id"]

    now = datetime.now(UTC)
    booking_resp = await async_client.post(
        f"/api/v1/equipment/{item_id}/bookings",
        json={
            "show_brief_id": str(brief.id),
            "call_time": now.isoformat(),
            "wrap_time": (now + timedelta(hours=4)).isoformat(),
        },
    )
    assert booking_resp.status_code == 409


@pytest.mark.asyncio
async def test_double_booking_returns_409(async_client, db_session, set_current_user) -> None:
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})

    create_resp = await async_client.post("/api/v1/equipment", json=_item_payload())
    item_id = create_resp.json()["id"]
    now = datetime.now(UTC)

    await async_client.post(
        f"/api/v1/equipment/{item_id}/bookings",
        json={
            "show_brief_id": str(brief_a.id),
            "call_time": now.isoformat(),
            "wrap_time": (now + timedelta(hours=4)).isoformat(),
        },
    )

    conflict_resp = await async_client.post(
        f"/api/v1/equipment/{item_id}/bookings",
        json={
            "show_brief_id": str(brief_b.id),
            "call_time": (now + timedelta(hours=2)).isoformat(),
            "wrap_time": (now + timedelta(hours=6)).isoformat(),
        },
    )
    assert conflict_resp.status_code == 409


@pytest.mark.asyncio
async def test_show_brief_aggregate_view_spans_multiple_items(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    now = datetime.now(UTC)

    item_a_resp = await async_client.post("/api/v1/equipment", json=_item_payload())
    item_b_resp = await async_client.post(
        "/api/v1/equipment", json=_item_payload(equipment_type="microphone")
    )

    await async_client.post(
        f"/api/v1/equipment/{item_a_resp.json()['id']}/bookings",
        json={
            "show_brief_id": str(brief.id),
            "call_time": now.isoformat(),
            "wrap_time": (now + timedelta(hours=4)).isoformat(),
        },
    )
    await async_client.post(
        f"/api/v1/equipment/{item_b_resp.json()['id']}/bookings",
        json={
            "show_brief_id": str(brief.id),
            "call_time": now.isoformat(),
            "wrap_time": (now + timedelta(hours=2)).isoformat(),
        },
    )

    resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/equipment-bookings")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access_equipment(async_client, set_current_user) -> None:
    set_current_user("anchor-1", {"anchor"})
    resp = await async_client.get("/api/v1/equipment")
    assert resp.status_code == 403
