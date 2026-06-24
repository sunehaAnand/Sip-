"""POL-SIP-039: full M07 pre-production integration test.

Starts from an already-approved ShowBrief (pre-production shouldn't start
before a show clears M06, per CLAUDE.md's "nothing enters production
without completing the prior stage") and drives the three pieces this
ticket names explicitly: the Script 7-stage state machine end to end,
GuestProfile + question bank CRUD, and CrewAssignment booking — then
verifies the full F5 audit trail is internally consistent across all of
it. Research docs (033) and notifications (038) already have dedicated
coverage elsewhere, so this test doesn't re-test them.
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
        name=f"Preproduction Lifecycle Source {uuid4()}",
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
        external_id=f"preproduction-item-{uuid4()}",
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
    """Same approval sequence as POL-SIP-032 — pre-production starts only
    after a brief clears all 3 M06 stages.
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
            "episode_number": 21,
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


@pytest.mark.asyncio
async def test_full_preproduction_lifecycle(async_client, db_session, set_current_user) -> None:
    item, fmt = await _seed_pipeline_inputs(db_session)
    brief_id = await _create_and_fully_approve_brief(async_client, set_current_user, item, fmt)

    # --- Script state machine: outline -> ... -> locked ------------------
    set_current_user("pm-1", {"production_manager"})
    create_script_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/scripts", json={"content": "Opening outline"}
    )
    assert create_script_resp.status_code == 201
    script_v1 = create_script_resp.json()
    assert script_v1["stage"] == "outline"

    stages = ["draft1", "draft2", "review", "approval", "final", "locked"]
    latest_script = script_v1
    for stage in stages:
        advance_resp = await async_client.post(
            f"/api/v1/show-briefs/{brief_id}/scripts/advance",
            json={"content": f"Script content at {stage}", "stage": stage},
        )
        assert advance_resp.status_code == 200
        latest_script = advance_resp.json()
        assert latest_script["stage"] == stage

    assert latest_script["stage"] == "locked"
    locked_attempt_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/scripts/advance",
        json={"content": "trying to edit locked", "stage": "locked"},
    )
    assert locked_attempt_resp.status_code == 409

    history_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/scripts")
    history_stages = [s["stage"] for s in history_resp.json()]
    assert history_stages == ["outline", *stages]

    # --- Guest question bank CRUD ----------------------------------------
    set_current_user("gm-1", {"guest_manager"})
    guest_resp = await async_client.post(
        "/api/v1/guests",
        json={
            "name": f"Dr. Asha Rao {uuid4()}",
            "title": "Economist",
            "domain_expertise": ["taxation", "fiscal policy"],
            "social_presence": "50k followers on X",
            "previous_appearances": 2,
            "on_camera_comfort": "high",
            "language_preference": "English",
            "email": "asha@example.com",
        },
    )
    assert guest_resp.status_code == 201
    guest_id = guest_resp.json()["id"]

    icebreaker_resp = await async_client.post(
        f"/api/v1/guests/{guest_id}/questions",
        json={"category": "icebreaker", "text": "Welcome — how are you feeling about today?"},
    )
    assert icebreaker_resp.status_code == 201
    core_resp = await async_client.post(
        f"/api/v1/guests/{guest_id}/questions",
        json={
            "category": "core_topic",
            "text": "How will the new tax slabs affect middle-income earners?",
            "order_index": 1,
        },
    )
    assert core_resp.status_code == 201
    core_question_id = core_resp.json()["id"]
    closing_resp = await async_client.post(
        f"/api/v1/guests/{guest_id}/questions",
        json={"category": "closing", "text": "Any final thoughts for our viewers?"},
    )
    assert closing_resp.status_code == 201
    closing_question_id = closing_resp.json()["id"]

    update_resp = await async_client.patch(
        f"/api/v1/guests/{guest_id}/questions/{core_question_id}",
        json={"notes": "Tie back to her 2024 op-ed on bracket creep"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["notes"] == "Tie back to her 2024 op-ed on bracket creep"

    delete_resp = await async_client.delete(
        f"/api/v1/guests/{guest_id}/questions/{closing_question_id}"
    )
    assert delete_resp.status_code == 204

    final_questions_resp = await async_client.get(f"/api/v1/guests/{guest_id}/questions")
    final_categories = [q["category"] for q in final_questions_resp.json()]
    assert final_categories == ["icebreaker", "core_topic"]  # closing was deleted

    # --- Crew assignment ---------------------------------------------------
    set_current_user("pm-1", {"production_manager"})
    now = datetime.now(UTC)
    director_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/crew",
        json={
            "crew_member_name": f"Director {uuid4()}",
            "crew_member_contact": "director@example.com",
            "role": "director",
            "call_time": now.isoformat(),
            "wrap_time": (now + timedelta(hours=5)).isoformat(),
            "location": "Studio 2",
        },
    )
    assert director_resp.status_code == 201
    director_id = director_resp.json()["id"]

    camera_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/crew",
        json={
            "crew_member_name": f"Camera Op {uuid4()}",
            "crew_member_contact": "+911234500000",
            "role": "camera_operator",
            "call_time": now.isoformat(),
            "wrap_time": (now + timedelta(hours=5)).isoformat(),
            "location": "Studio 2",
        },
    )
    assert camera_resp.status_code == 201

    confirm_resp = await async_client.patch(
        f"/api/v1/show-briefs/{brief_id}/crew/{director_id}", json={"confirmed": True}
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["confirmed"] is True

    crew_list_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/crew")
    assert len(crew_list_resp.json()) == 2

    call_sheet_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}/crew/call-sheet")
    assert call_sheet_resp.status_code == 200
    assert call_sheet_resp.content.startswith(b"%PDF")

    # --- F5 audit trail is internally consistent across all of M07 -------
    brief_audit = await _audit_entries_for(db_session, brief_id)
    assert [e.action for e in brief_audit] == ["show_brief.created", "show_brief.submitted"]

    script_audit = await _audit_entries_for(db_session, script_v1["id"])
    assert script_audit[0].action == "script.created"
    assert script_audit[0].actor_sub == "pm-1"

    locked_audit = await _audit_entries_for(db_session, latest_script["id"])
    assert locked_audit[0].action == "script.stage_advanced"

    guest_audit = await _audit_entries_for(db_session, guest_id)
    assert [e.action for e in guest_audit] == ["guest_profile.created"]

    core_question_audit = await _audit_entries_for(db_session, core_question_id)
    assert [e.action for e in core_question_audit] == [
        "guest_question.created",
        "guest_question.updated",
    ]

    closing_question_audit = await _audit_entries_for(db_session, closing_question_id)
    assert [e.action for e in closing_question_audit] == [
        "guest_question.created",
        "guest_question.deleted",
    ]

    director_audit = await _audit_entries_for(db_session, director_id)
    assert [e.action for e in director_audit] == [
        "crew_assignment.created",
        "crew_assignment.updated",
    ]
    assert director_audit[0].actor_sub == "pm-1"
    assert director_audit[1].after["confirmed"] is True
