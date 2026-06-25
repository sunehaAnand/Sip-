import pytest

import app.services.broadcast_gate_notifications as notif_module
from app.core.config import RoleContact, settings
from app.models.broadcast_approval import BroadcastGate
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.services.broadcast_gate_notifications import (
    notify_gate_cleared,
    notify_gate_escalated,
    notify_gate_rejected,
    notify_gate_submitted,
)


def _fake_brief() -> ShowBrief:
    return ShowBrief(
        content_item_id="00000000-0000-0000-0000-000000000001",
        format_id="00000000-0000-0000-0000-000000000002",
        title="Budget Battle",
        topic="Union Budget 2026",
        angle="Middle class impact",
        why_selected="x",
        why_now="x",
        why_important="x",
        what_impact="x",
        what_awareness="x",
        audience_profile="x",
        episode_number=1,
        status=ShowBriefStatus.APPROVED,
        created_by="creator-1",
    )


@pytest.fixture(autouse=True)
def _isolate_recipients(monkeypatch):
    # Settings is a module-level singleton — isolate each test's recipient
    # config so they don't leak across tests in this file.
    monkeypatch.setattr(settings, "notification_recipients", {})
    yield


@pytest.mark.asyncio
async def test_notify_gate_submitted_skips_silently_when_no_recipient(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(
        notif_module.f2_notifications, "send_email", lambda **kw: calls.append(kw)
    )

    await notify_gate_submitted(_fake_brief(), BroadcastGate.LEGAL)

    assert calls == []  # no recipient configured for legal_team -> no-op


@pytest.mark.asyncio
async def test_notify_gate_submitted_sends_email_and_whatsapp_to_gate_role(monkeypatch) -> None:
    settings.notification_recipients = {
        "legal_team": RoleContact(email="legal@politikos.in", whatsapp_phone="+911111111111")
    }
    settings.whatsapp_template_id_broadcast_gate_submitted = "tmpl_submitted"

    email_calls = []
    whatsapp_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    async def fake_send_whatsapp(**kwargs):
        whatsapp_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)
    monkeypatch.setattr(notif_module.f2_notifications, "send_whatsapp", fake_send_whatsapp)

    await notify_gate_submitted(_fake_brief(), BroadcastGate.LEGAL)

    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "legal@politikos.in"
    assert len(whatsapp_calls) == 1
    assert whatsapp_calls[0]["to_phone"] == "+911111111111"
    assert whatsapp_calls[0]["template_id"] == "tmpl_submitted"


@pytest.mark.asyncio
async def test_notify_gate_cleared_hands_off_to_next_gate_role(monkeypatch) -> None:
    settings.notification_recipients = {
        "executive_producer": RoleContact(email="ep@politikos.in"),
    }

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_gate_cleared(
        _fake_brief(), BroadcastGate.LEGAL, next_gate=BroadcastGate.EDITORIAL
    )

    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "ep@politikos.in"
    assert "editorial" in email_calls[0]["subject"]


@pytest.mark.asyncio
async def test_notify_gate_cleared_final_gate_notifies_executive_producer(monkeypatch) -> None:
    settings.notification_recipients = {
        "executive_producer": RoleContact(email="ep@politikos.in"),
    }

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_gate_cleared(_fake_brief(), BroadcastGate.MANAGEMENT, next_gate=None)

    assert len(email_calls) == 1
    assert "fully cleared" in email_calls[0]["subject"]


@pytest.mark.asyncio
async def test_notify_gate_rejected_notifies_executive_producer(monkeypatch) -> None:
    settings.notification_recipients = {
        "executive_producer": RoleContact(email="ep@politikos.in"),
    }

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_gate_rejected(_fake_brief(), BroadcastGate.LEGAL)

    assert len(email_calls) == 1
    assert "rejected" in email_calls[0]["subject"]


@pytest.mark.asyncio
async def test_notify_gate_escalated_notifies_gate_role_with_hours_pending(monkeypatch) -> None:
    settings.notification_recipients = {
        "legal_team": RoleContact(email="legal@politikos.in"),
    }

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_gate_escalated(_fake_brief(), BroadcastGate.LEGAL, hours_pending=52)

    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "legal@politikos.in"
    assert "ESCALATION" in email_calls[0]["subject"]
    assert "52" in email_calls[0]["body"]


@pytest.mark.asyncio
async def test_notification_failure_is_swallowed_not_raised(monkeypatch) -> None:
    settings.notification_recipients = {
        "legal_team": RoleContact(email="legal@politikos.in"),
    }

    async def failing_send_email(**kwargs):
        raise RuntimeError("SES is down")

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", failing_send_email)

    # Must not raise — a notification outage can't be allowed to block a gate transition.
    await notify_gate_submitted(_fake_brief(), BroadcastGate.LEGAL)
