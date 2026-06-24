from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

import app.services.preproduction_notifications as notif_module
from app.core.config import RoleContact, settings
from app.models.crew_assignment import CrewAssignment, CrewRole
from app.models.guest_profile import GuestProfile, OnCameraComfort
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.services.preproduction_notifications import (
    notify_crew_assigned,
    notify_guest_confirmation_requested,
    notify_script_ready,
)


def _fake_brief() -> ShowBrief:
    return ShowBrief(
        content_item_id=uuid4(),
        format_id=uuid4(),
        title="Tax Reform Brief",
        topic="Tax Reform",
        angle="Middle class impact",
        why_selected="x",
        why_now="x",
        why_important="x",
        what_impact="x",
        what_awareness="x",
        audience_profile="x",
        episode_number=7,
        status=ShowBriefStatus.PENDING_APPROVAL,
        created_by="creator-1",
    )


def _fake_assignment(**overrides) -> CrewAssignment:
    now = datetime.now(UTC)
    data = {
        "show_brief_id": uuid4(),
        "crew_member_name": "Priya Nair",
        "crew_member_contact": "priya@example.com",
        "role": CrewRole.CAMERA_OPERATOR,
        "call_time": now,
        "wrap_time": now + timedelta(hours=4),
        "location": "Studio 2",
        "confirmed": False,
        "created_by": "pm-1",
    }
    data.update(overrides)
    return CrewAssignment(**data)


def _fake_guest(**overrides) -> GuestProfile:
    data = {
        "name": "Dr. Asha Rao",
        "title": "Economist",
        "domain_expertise": ["taxation"],
        "social_presence": "50k followers",
        "previous_appearances": 0,
        "on_camera_comfort": OnCameraComfort.HIGH,
        "language_preference": "English",
        "email": None,
        "whatsapp_phone": None,
    }
    data.update(overrides)
    return GuestProfile(**data)


@pytest.fixture(autouse=True)
def _isolate_recipients(monkeypatch):
    monkeypatch.setattr(settings, "notification_recipients", {})
    yield


@pytest.mark.asyncio
async def test_notify_crew_assigned_routes_email_contact_to_email(monkeypatch) -> None:
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    assignment = _fake_assignment(crew_member_contact="priya@example.com")
    await notify_crew_assigned(assignment)

    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "priya@example.com"


@pytest.mark.asyncio
async def test_notify_crew_assigned_routes_phone_contact_to_whatsapp(monkeypatch) -> None:
    whatsapp_calls = []

    async def fake_send_whatsapp(**kwargs):
        whatsapp_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_whatsapp", fake_send_whatsapp)
    monkeypatch.setattr(settings, "whatsapp_template_id_crew_assigned", "tmpl_crew_assigned")

    assignment = _fake_assignment(crew_member_contact="+911234567890")
    await notify_crew_assigned(assignment)

    assert len(whatsapp_calls) == 1
    assert whatsapp_calls[0]["to_phone"] == "+911234567890"


@pytest.mark.asyncio
async def test_notify_guest_confirmation_uses_guest_contact_fields(monkeypatch) -> None:
    email_calls = []
    whatsapp_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    async def fake_send_whatsapp(**kwargs):
        whatsapp_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)
    monkeypatch.setattr(notif_module.f2_notifications, "send_whatsapp", fake_send_whatsapp)
    monkeypatch.setattr(
        settings, "whatsapp_template_id_guest_confirmation_requested", "tmpl_guest_confirm"
    )

    guest = _fake_guest(email="asha@example.com", whatsapp_phone="+919876543210")
    brief = _fake_brief()
    await notify_guest_confirmation_requested(guest, brief)

    assert email_calls[0]["to_email"] == "asha@example.com"
    assert whatsapp_calls[0]["to_phone"] == "+919876543210"
    assert "Tax Reform Brief" in email_calls[0]["subject"]


@pytest.mark.asyncio
async def test_notify_guest_confirmation_skips_silently_with_no_contact(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(
        notif_module.f2_notifications, "send_email", lambda **kw: calls.append(kw)
    )

    guest = _fake_guest()  # no email/whatsapp_phone
    await notify_guest_confirmation_requested(guest, _fake_brief())

    assert calls == []


@pytest.mark.asyncio
async def test_notify_script_ready_notifies_anchor_and_production_manager(monkeypatch) -> None:
    settings.notification_recipients = {
        "anchor": RoleContact(email="anchor@politikos.in"),
        "production_manager": RoleContact(email="pm@politikos.in"),
    }
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_script_ready(_fake_brief())

    recipients = {c["to_email"] for c in email_calls}
    assert recipients == {"anchor@politikos.in", "pm@politikos.in"}


@pytest.mark.asyncio
async def test_notify_script_ready_skips_roles_with_no_recipient(monkeypatch) -> None:
    settings.notification_recipients = {"anchor": RoleContact(email="anchor@politikos.in")}
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_script_ready(_fake_brief())

    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "anchor@politikos.in"


@pytest.mark.asyncio
async def test_notification_failure_is_swallowed_not_raised(monkeypatch) -> None:
    async def failing_send_email(**kwargs):
        raise RuntimeError("SES is down")

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", failing_send_email)

    assignment = _fake_assignment(crew_member_contact="priya@example.com")
    # Must not raise — a notification outage can't block the booking.
    await notify_crew_assigned(assignment)
