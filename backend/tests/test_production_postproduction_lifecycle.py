"""POL-SIP-047: full M08/M09 production and post-production integration test.

Starts from an already-approved ShowBrief (same precondition as
POL-SIP-039's M07 test) and drives the three pieces this ticket names
explicitly: equipment conflict detection, the go/no-go gate, and edit
version state transitions — then verifies the F5 audit trail is
internally consistent across all of it. QC checklist (044) already has
dedicated coverage in test_qc_checklist.py / test_qc_checklist_endpoint.py,
so this test doesn't re-test it.
"""
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat


async def _audit_entries_for(db_session, entity_id: UUID | str) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _seed_pipeline_inputs(db_session) -> tuple[ContentItem, ShowFormat]:
    source = IntelligenceSource(
        name=f"Production Lifecycle Source {uuid4()}",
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
        external_id=f"production-item-{uuid4()}",
        body="Government unveils sweeping tax reform amid public debate.",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name=f"Panel Discussion {uuid4()}",
        purpose="Multi-guest debate on a current topic",
        format_type="panel_discussion",
        ideal_duration_min=20,
        ideal_duration_max=35,
        guest_count_min=3,
        guest_count_max=5,
        best_for="Controversial topics needing multiple viewpoints",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(fmt)
    await db_session.commit()
    return item, fmt


async def _create_and_fully_approve_brief(async_client, set_current_user, item, fmt) -> str:
    """Same approval sequence as POL-SIP-032/039 — production shouldn't
    start before a show clears M06.
    """
    set_current_user("content-lead-1", {"content_lead"})
    create_resp = await async_client.post(
        "/api/v1/show-briefs",
        json={
            "content_item_id": str(item.id),
            "format_id": str(fmt.id),
            "title": "Tax Reform: What It Means For You",
            "topic": "Tax Reform",
            "angle": "How the new tax slabs hit the middle class",
            "why_selected": "High public interest and direct financial impact",
            "why_now": "Reform was announced this week",
            "why_important": "Affects every taxpayer",
            "what_impact": "Viewers understand their new tax liability",
            "what_awareness": "Raises awareness of new compliance deadlines",
            "audience_profile": "Working professionals, 25-45",
            "episode_number": 22,
        },
    )
    assert create_resp.status_code == 201
    brief_id = create_resp.json()["id"]

    await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")
    content_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/approve", json={}
    )
    assert content_resp.status_code == 200

    set_current_user("exec-1", {"executive_producer"})
    editorial_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/editorial/approve", json={}
    )
    assert editorial_resp.status_code == 200
    management_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/management/approve", json={}
    )
    assert management_resp.status_code == 200

    brief_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert brief_resp.json()["status"] == "approved"
    return brief_id


async def _create_second_approved_brief(async_client, set_current_user, db_session) -> str:
    """A second, unrelated show that competes for the same camera —
    needed to exercise cross-brief equipment conflict detection.
    """
    item, fmt = await _seed_pipeline_inputs(db_session)
    set_current_user("content-lead-1", {"content_lead"})
    create_resp = await async_client.post(
        "/api/v1/show-briefs",
        json={
            "content_item_id": str(item.id),
            "format_id": str(fmt.id),
            "title": "Budget Special",
            "topic": "Union Budget",
            "angle": "What the budget means for small businesses",
            "why_selected": "High public interest",
            "why_now": "Budget session this week",
            "why_important": "Affects every business owner",
            "what_impact": "Viewers understand new compliance burden",
            "what_awareness": "Raises awareness of filing deadlines",
            "audience_profile": "Small business owners, 30-55",
            "episode_number": 23,
        },
    )
    assert create_resp.status_code == 201
    return create_resp.json()["id"]


@pytest.mark.asyncio
async def test_full_production_postproduction_lifecycle(
    async_client, db_session, set_current_user
) -> None:
    item, fmt = await _seed_pipeline_inputs(db_session)
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, item, fmt)
    other_brief_id = await _create_second_approved_brief(
        async_client, set_current_user, db_session
    )

    # --- M08: equipment conflict detection --------------------------------
    set_current_user("pm-1", {"production_manager"})
    camera_resp = await async_client.post(
        "/api/v1/equipment",
        json={"name": f"Camera B {uuid4()}", "equipment_type": "camera"},
    )
    assert camera_resp.status_code == 201
    camera_id = camera_resp.json()["id"]

    now = datetime.now(UTC)
    booking_resp = await async_client.post(
        f"/api/v1/equipment/{camera_id}/bookings",
        json={
            "show_brief_id": brief_id,
            "call_time": now.isoformat(),
            "wrap_time": (now + timedelta(hours=4)).isoformat(),
        },
    )
    assert booking_resp.status_code == 201
    booking_id = booking_resp.json()["id"]

    # Same camera, overlapping window, different show -> conflict
    conflict_resp = await async_client.post(
        f"/api/v1/equipment/{camera_id}/bookings",
        json={
            "show_brief_id": other_brief_id,
            "call_time": (now + timedelta(hours=1)).isoformat(),
            "wrap_time": (now + timedelta(hours=5)).isoformat(),
        },
    )
    assert conflict_resp.status_code == 409

    # Non-overlapping window for the other show is fine
    clear_resp = await async_client.post(
        f"/api/v1/equipment/{camera_id}/bookings",
        json={
            "show_brief_id": other_brief_id,
            "call_time": (now + timedelta(hours=5)).isoformat(),
            "wrap_time": (now + timedelta(hours=8)).isoformat(),
        },
    )
    assert clear_resp.status_code == 201

    # Trying to stretch the first booking into the second's window also conflicts
    update_conflict_resp = await async_client.patch(
        f"/api/v1/equipment/{camera_id}/bookings/{booking_id}",
        json={"wrap_time": (now + timedelta(hours=6)).isoformat()},
    )
    assert update_conflict_resp.status_code == 409

    bookings_for_brief_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief_id}/equipment-bookings"
    )
    assert len(bookings_for_brief_resp.json()) == 1

    # --- M08: go/no-go gate -------------------------------------------------
    go_no_go_resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/go-no-go")
    assert go_no_go_resp.status_code == 201
    assert go_no_go_resp.json()["status"] == "pending"

    go_no_go_items = [
        "crew_confirmed",
        "equipment_ready",
        "script_locked",
        "guest_confirmed",
        "location_secured",
        "power_connectivity_verified",
        "av_equipment_tested",
        "lighting_verified",
        "legal_clearance",
        "safety_check",
    ]
    for gn_item in go_no_go_items[:-1]:
        resp = await async_client.post(
            f"/api/v1/show-briefs/{brief_id}/go-no-go/items/{gn_item}/sign-off",
            json={"passed": True},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "pending"

    # last item fails -> immediate no_go, even with everything else passed
    failed_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/go-no-go/items/safety_check/sign-off",
        json={"passed": False, "notes": "Fire exit blocked"},
    )
    assert failed_resp.status_code == 200
    assert failed_resp.json()["status"] == "no_go"

    # corrected and re-signed -> recovers to go
    recovered_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/go-no-go/items/safety_check/sign-off",
        json={"passed": True, "notes": "Cleared"},
    )
    assert recovered_resp.status_code == 200
    assert recovered_resp.json()["status"] == "go"

    # --- M09: edit version state transitions --------------------------------
    set_current_user("editor-1", {"editor"})
    raw_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/edit-versions",
        files={"file": ("raw.mp4", b"raw footage bytes", "video/mp4")},
    )
    assert raw_resp.status_code == 201
    raw_version = raw_resp.json()
    assert raw_version["level"] == "raw"

    levels = ["rough", "fine", "master"]
    latest_version = raw_version
    for level in levels:
        advance_resp = await async_client.post(
            f"/api/v1/show-briefs/{brief_id}/edit-versions/advance",
            data={"level": level},
            files={"file": (f"{level}.mp4", f"content at {level}".encode(), "video/mp4")},
        )
        assert advance_resp.status_code == 200
        latest_version = advance_resp.json()
        assert latest_version["level"] == level

    assert latest_version["level"] == "master"

    # master has no next level, but a same-level revision is still allowed
    revision_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/edit-versions/advance",
        data={"level": "master", "diff_metadata": '{"notes": "fixed audio sync"}'},
        files={"file": ("master-v2.mp4", b"master fixed", "video/mp4")},
    )
    assert revision_resp.status_code == 200
    assert revision_resp.json()["level"] == "master"
    assert revision_resp.json()["diff_metadata"] == {"notes": "fixed audio sync"}
    final_version_id = revision_resp.json()["id"]

    set_current_user("exec-1", {"executive_producer"})
    sign_off_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/edit-versions/{final_version_id}/sign-off"
    )
    assert sign_off_resp.status_code == 200
    assert sign_off_resp.json()["signed_off_by"] == "exec-1"

    history_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/edit-versions")
    history_levels = [v["level"] for v in history_resp.json()]
    assert history_levels == ["raw", "rough", "fine", "master", "master"]

    # --- F5 audit trail is internally consistent across all of M08/M09 -----
    camera_audit = await _audit_entries_for(db_session, camera_id)
    assert [e.action for e in camera_audit] == ["equipment_item.created"]

    booking_audit = await _audit_entries_for(db_session, booking_id)
    assert [e.action for e in booking_audit] == ["equipment_booking.created"]
    assert booking_audit[0].actor_sub == "pm-1"

    go_no_go_audit = await _audit_entries_for(db_session, go_no_go_resp.json()["id"])
    actions = [e.action for e in go_no_go_audit]
    # 1 create + 9 items signed off once + safety_check signed off twice
    # (fail, then recover) = 1 create + 11 sign-offs
    assert actions == ["go_no_go.created"] + ["go_no_go.item_signed_off"] * 11
    assert all(e.actor_sub == "pm-1" for e in go_no_go_audit)

    raw_version_audit = await _audit_entries_for(db_session, raw_version["id"])
    assert raw_version_audit[0].action == "edit_version.created"
    assert raw_version_audit[0].actor_sub == "editor-1"

    final_version_audit = await _audit_entries_for(db_session, final_version_id)
    final_actions = [e.action for e in final_version_audit]
    assert final_actions == ["edit_version.revised", "edit_version.signed_off"]
    assert final_version_audit[1].actor_sub == "exec-1"
