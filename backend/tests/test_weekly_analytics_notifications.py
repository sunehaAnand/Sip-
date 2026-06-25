from datetime import UTC, date, datetime

import pytest

import app.services.weekly_analytics_notifications as notif_module
from app.core.config import RoleContact, settings
from app.models.weekly_analytics_report import WeeklyAnalyticsReport
from app.services.weekly_analytics_notifications import notify_weekly_report


def _fake_report(*, underperformers: list[dict] | None = None) -> WeeklyAnalyticsReport:
    return WeeklyAnalyticsReport(
        week_start_date=date(2030, 1, 7),
        top_shows=[
            {
                "show_brief_id": "x",
                "title": "Tax Reform Special",
                "topic": "Tax",
                "total_reach": 1000,
            }
        ],
        top_topics=[{"topic": "Tax", "total_reach": 1000}],
        underperformers=underperformers or [],
        generated_at=datetime.now(UTC),
    )


@pytest.fixture(autouse=True)
def _isolate_recipients(monkeypatch):
    monkeypatch.setattr(settings, "notification_recipients", {})
    yield


@pytest.mark.asyncio
async def test_skips_silently_when_no_recipient_configured(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(
        notif_module.f2_notifications, "send_email", lambda **kw: calls.append(kw)
    )

    await notify_weekly_report(date(2030, 1, 7), _fake_report())

    assert calls == []


@pytest.mark.asyncio
async def test_sends_email_with_top_shows_and_topics(monkeypatch) -> None:
    settings.notification_recipients = {
        "analytics_lead": RoleContact(email="analytics@politikos.in")
    }
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    await notify_weekly_report(date(2030, 1, 7), _fake_report())

    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "analytics@politikos.in"
    assert "2030-01-07" in email_calls[0]["subject"]
    assert "Tax Reform Special" in email_calls[0]["body"]
    assert "underperformer" not in email_calls[0]["subject"].lower()


@pytest.mark.asyncio
async def test_subject_flags_underperformer_count(monkeypatch) -> None:
    settings.notification_recipients = {
        "analytics_lead": RoleContact(email="analytics@politikos.in")
    }
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    report = _fake_report(
        underperformers=[
            {"show_brief_id": "y", "title": "Slow Show", "total_reach": 10, "average_reach": 500}
        ]
    )
    await notify_weekly_report(date(2030, 1, 7), report)

    assert "1 underperformer" in email_calls[0]["subject"]
    assert "Slow Show" in email_calls[0]["body"]


@pytest.mark.asyncio
async def test_notification_failure_is_swallowed_not_raised(monkeypatch) -> None:
    settings.notification_recipients = {
        "analytics_lead": RoleContact(email="analytics@politikos.in")
    }

    async def failing_send_email(**kwargs):
        raise RuntimeError("SES is down")

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", failing_send_email)

    # Must not raise — a notification outage can't be allowed to block report generation.
    await notify_weekly_report(date(2030, 1, 7), _fake_report())
