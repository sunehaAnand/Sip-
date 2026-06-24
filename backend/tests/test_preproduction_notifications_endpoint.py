from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

import app.services.preproduction_notifications as notif_module
from app.core.config import RoleContact, settings
from app.models.content_item import ContentItem
from app.models.guest_profile import OnCameraComfort
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Notif Test Source {uuid4()}",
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
        external_id=f"notif-item-{uuid4()}",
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


@pytest.mark.asyncio
async def test_creating_crew_assignment_fires_notification(
    async_client, db_session, monkeypatch, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    now = datetime.now(UTC)
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/crew",
        json={
            # No test-scoping field on crew_assignment, and the name is the
            # conflict-detection key — must be unique across all tests.
            "crew_member_name": f"Crew Member {uuid4()}",
            "crew_member_contact": "priya@example.com",
            "role": "camera_operator",
            "call_time": now.isoformat(),
            "wrap_time": (now + timedelta(hours=4)).isoformat(),
            "location": "Studio 2",
        },
    )
    assert resp.status_code == 201
    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "priya@example.com"


@pytest.mark.asyncio
async def test_request_guest_confirmation_endpoint(
    async_client, db_session, monkeypatch, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("gm-1", {"guest_manager"})

    create_resp = await async_client.post(
        "/api/v1/guests",
        json={
            "name": "Dr. Asha Rao",
            "title": "Economist",
            "domain_expertise": ["taxation"],
            "social_presence": "50k followers",
            "previous_appearances": 0,
            "on_camera_comfort": OnCameraComfort.HIGH.value,
            "language_preference": "English",
            "email": "asha@example.com",
        },
    )
    guest_id = create_resp.json()["id"]

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    set_current_user("cl-1", {"content_lead"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/guests/{guest_id}/request-confirmation"
    )
    assert resp.status_code == 202
    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "asha@example.com"


@pytest.mark.asyncio
async def test_request_guest_confirmation_returns_422_when_no_contact(
    async_client, db_session, set_current_user
) -> None:
    set_current_user("gm-1", {"guest_manager"})
    brief = await _make_show_brief(db_session)

    create_resp = await async_client.post(
        "/api/v1/guests",
        json={
            "name": "No Contact Guest",
            "title": "Analyst",
            "domain_expertise": ["policy"],
            "social_presence": "n/a",
            "previous_appearances": 0,
            "on_camera_comfort": OnCameraComfort.LOW.value,
            "language_preference": "English",
        },
    )
    guest_id = create_resp.json()["id"]

    set_current_user("cl-1", {"content_lead"})
    resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/guests/{guest_id}/request-confirmation"
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_script_advancing_to_final_fires_notification(
    async_client, db_session, monkeypatch, set_current_user
) -> None:
    monkeypatch.setattr(
        settings, "notification_recipients", {"anchor": RoleContact(email="anchor@politikos.in")}
    )
    brief = await _make_show_brief(db_session)
    set_current_user("pm-1", {"production_manager"})

    await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts", json={"content": "outline"}
    )
    for stage in ["draft1", "draft2", "review", "approval"]:
        await async_client.post(
            f"/api/v1/show-briefs/{brief.id}/scripts/advance",
            json={"content": f"content at {stage}", "stage": stage},
        )

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    final_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts/advance",
        json={"content": "final script", "stage": "final"},
    )
    assert final_resp.status_code == 200
    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "anchor@politikos.in"

    # Revising again while still at "final" must not re-notify.
    email_calls.clear()
    revise_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/scripts/advance",
        json={"content": "final script v2", "stage": "final"},
    )
    assert revise_resp.status_code == 200
    assert email_calls == []
