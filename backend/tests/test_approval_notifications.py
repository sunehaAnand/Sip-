import pytest

import app.services.approval_notifications as notif_module
from app.core.config import RoleContact, settings
from app.models.show_approval import ApprovalStage
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.services.approval_notifications import (
    notify_stage_approved,
    notify_stage_rejected,
    notify_stage_submitted,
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
        status=ShowBriefStatus.PENDING_APPROVAL,
        created_by="creator-1",
    )


@pytest.fixture(autouse=True)
def _isolate_recipients(monkeypatch):
    # Settings is a module-level singleton — isolate each test's recipient
    # config so they don't leak across tests in this file.
    monkeypatch.setattr(settings, "notification_recipients", {})
    yield


@pytest.mark.asyncio
async def test_notify_stage_submitted_skips_silently_when_no_recipient(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(
        notif_module.f2_notifications, "send_email", lambda **kw: calls.append(kw)
    )

    await notify_stage_submitted(_fake_brief(), ApprovalStage.CONTENT)

    assert calls == []  # no recipient configured for content_lead -> no-op


@pytest.mark.asyncio
async def test_notify_stage_submitted_sends_email_and_whatsapp_to_stage_role(monkeypatch) -> None:
    settings.notification_recipients = {
        "content_lead": RoleContact(email="lead@politikos.in", whatsapp_phone="+911111111111")
    }
    settings.whatsapp_template_id_stage_submitted = "tmpl_submitted"

    email_calls = []
    whatsapp_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    async def fake_send_whatsapp(**kwargs):
        whatsapp_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)
    monkeypatch.setattr(notif_module.f2_notifications, "send_whatsapp", fake_send_whatsapp)

    await notify_stage_submitted(_fake_brief(), ApprovalStage.CONTENT)

    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "lead@politikos.in"
    assert len(whatsapp_calls) == 1
    assert whatsapp_calls[0]["to_phone"] == "+911111111111"
    assert whatsapp_calls[0]["template_id"] == "tmpl_submitted"


@pytest.mark.asyncio
async def test_notify_stage_approved_hands_off_to_next_stage_role(monkeypatch) -> None:
    settings.notification_recipients = {
        "executive_producer": RoleContact(email="ep@politikos.in"),
    }

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_stage_approved(
        _fake_brief(), ApprovalStage.CONTENT, next_stage=ApprovalStage.EDITORIAL
    )

    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "ep@politikos.in"
    assert "editorial" in email_calls[0]["subject"]


@pytest.mark.asyncio
async def test_notify_stage_approved_final_stage_notifies_content_lead(monkeypatch) -> None:
    settings.notification_recipients = {
        "content_lead": RoleContact(email="lead@politikos.in"),
    }

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_stage_approved(_fake_brief(), ApprovalStage.MANAGEMENT, next_stage=None)

    assert len(email_calls) == 1
    assert "fully approved" in email_calls[0]["subject"]


@pytest.mark.asyncio
async def test_notify_stage_rejected_notifies_content_lead(monkeypatch) -> None:
    settings.notification_recipients = {
        "content_lead": RoleContact(email="lead@politikos.in"),
    }

    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_stage_rejected(_fake_brief(), ApprovalStage.EDITORIAL)

    assert len(email_calls) == 1
    assert "rejected" in email_calls[0]["subject"]


@pytest.mark.asyncio
async def test_notification_failure_is_swallowed_not_raised(monkeypatch) -> None:
    settings.notification_recipients = {
        "content_lead": RoleContact(email="lead@politikos.in"),
    }

    async def failing_send_email(**kwargs):
        raise RuntimeError("SES is down")

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", failing_send_email)

    # Must not raise — a notification outage can't be allowed to block approvals.
    await notify_stage_submitted(_fake_brief(), ApprovalStage.CONTENT)
