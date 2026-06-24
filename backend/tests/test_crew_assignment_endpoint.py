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
        name=f"Crew Endpoint Test Source {uuid4()}",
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
        external_id=f"crew-endpoint-item-{uuid4()}",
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


def _payload(**overrides) -> dict:
    now = datetime.now(UTC)
    data = {
        "crew_member_name": f"Crew Member {uuid4()}",
        "crew_member_contact": "crew@example.com",
        "role": "camera_operator",
        "call_time": now.isoformat(),
        "wrap_time": (now + timedelta(hours=4)).isoformat(),
        "location": "Studio 2",
        "confirmed": False,
    }
    data.update(overrides)
    return data


@pytest.mark.asyncio
async def test_production_manager_can_create_list_get_update_delete(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})

    create_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/crew", json=_payload()
    )
    assert create_resp.status_code == 201
    assignment = create_resp.json()

    list_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/crew")
    assert list_resp.status_code == 200
    assert any(a["id"] == assignment["id"] for a in list_resp.json())

    get_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/crew/{assignment['id']}"
    )
    assert get_resp.status_code == 200

    update_resp = await async_client.patch(
        f"/api/v1/show-briefs/{brief.id}/crew/{assignment['id']}",
        json={"confirmed": True},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["confirmed"] is True

    delete_resp = await async_client.delete(
        f"/api/v1/show-briefs/{brief.id}/crew/{assignment['id']}"
    )
    assert delete_resp.status_code == 204

    get_after_delete_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/crew/{assignment['id']}"
    )
    assert get_after_delete_resp.status_code == 404

    audit_entries = await _audit_entries_for(db_session, assignment["id"])
    actions = [e.action for e in audit_entries]
    assert actions == [
        "crew_assignment.created",
        "crew_assignment.updated",
        "crew_assignment.deleted",
    ]


@pytest.mark.asyncio
async def test_double_booking_returns_409(async_client, db_session, set_current_user) -> None:
    brief_a = await _make_show_brief(db_session)
    brief_b = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    name = f"Crew Member {uuid4()}"
    now = datetime.now(UTC)

    await async_client.post(
        f"/api/v1/show-briefs/{brief_a.id}/crew",
        json=_payload(
            crew_member_name=name,
            call_time=now.isoformat(),
            wrap_time=(now + timedelta(hours=4)).isoformat(),
        ),
    )

    conflict_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_b.id}/crew",
        json=_payload(
            crew_member_name=name,
            call_time=(now + timedelta(hours=2)).isoformat(),
            wrap_time=(now + timedelta(hours=6)).isoformat(),
        ),
    )
    assert conflict_resp.status_code == 409


@pytest.mark.asyncio
async def test_anchor_can_read_but_not_write(async_client, db_session, set_current_user) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief.id}/crew", json=_payload())

    set_current_user("anchor-1", {"anchor"})
    read_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/crew")
    assert read_resp.status_code == 200

    write_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/crew", json=_payload()
    )
    assert write_resp.status_code == 403


@pytest.mark.asyncio
async def test_call_sheet_endpoint_returns_pdf(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})
    await async_client.post(f"/api/v1/show-briefs/{brief.id}/crew", json=_payload())

    resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/crew/call-sheet")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
