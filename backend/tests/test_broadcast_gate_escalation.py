from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

import app.services.broadcast_gate_notifications as notif_module
from app.core.config import RoleContact, settings
from app.models.broadcast_approval import BroadcastApproval, BroadcastApprovalStatus, BroadcastGate
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.broadcast_approval import clear_gate, start_broadcast_approval_workflow
from app.services.broadcast_gate_escalation import escalate_overdue_gates, find_bottleneck_gate

NOW = datetime(2026, 6, 25, 12, 0, tzinfo=UTC)


def _gate(gate: BroadcastGate, status: BroadcastApprovalStatus, *, created_at=NOW, cleared_at=None):
    return BroadcastApproval(
        id=uuid4(),
        show_brief_id=uuid4(),
        gate=gate,
        status=status,
        created_at=created_at,
        cleared_at=cleared_at,
    )


def test_first_pending_gate_waits_since_its_own_creation() -> None:
    created = NOW - timedelta(hours=10)
    gates = [
        _gate(BroadcastGate.LEGAL, BroadcastApprovalStatus.PENDING, created_at=created),
        _gate(BroadcastGate.EDITORIAL, BroadcastApprovalStatus.PENDING, created_at=created),
        _gate(BroadcastGate.MANAGEMENT, BroadcastApprovalStatus.PENDING, created_at=created),
    ]
    bottleneck = find_bottleneck_gate(gates)
    assert bottleneck is not None
    gate, waiting_since = bottleneck
    assert gate.gate is BroadcastGate.LEGAL
    assert waiting_since == created


def test_second_pending_gate_waits_since_prior_cleared_at() -> None:
    created = NOW - timedelta(hours=10)
    cleared = NOW - timedelta(hours=5)
    gates = [
        _gate(
            BroadcastGate.LEGAL,
            BroadcastApprovalStatus.CLEARED,
            created_at=created,
            cleared_at=cleared,
        ),
        _gate(BroadcastGate.EDITORIAL, BroadcastApprovalStatus.PENDING, created_at=created),
        _gate(BroadcastGate.MANAGEMENT, BroadcastApprovalStatus.PENDING, created_at=created),
    ]
    bottleneck = find_bottleneck_gate(gates)
    assert bottleneck is not None
    gate, waiting_since = bottleneck
    assert gate.gate is BroadcastGate.EDITORIAL
    assert waiting_since == cleared


def test_rejected_gate_means_no_bottleneck_left_to_escalate() -> None:
    gates = [
        _gate(
            BroadcastGate.LEGAL,
            BroadcastApprovalStatus.REJECTED,
            cleared_at=NOW - timedelta(hours=5),
        ),
        _gate(BroadcastGate.EDITORIAL, BroadcastApprovalStatus.PENDING),
        _gate(BroadcastGate.MANAGEMENT, BroadcastApprovalStatus.PENDING),
    ]
    assert find_bottleneck_gate(gates) is None


def test_all_cleared_means_no_bottleneck() -> None:
    gates = [
        _gate(BroadcastGate.LEGAL, BroadcastApprovalStatus.CLEARED, cleared_at=NOW),
        _gate(BroadcastGate.EDITORIAL, BroadcastApprovalStatus.CLEARED, cleared_at=NOW),
        _gate(BroadcastGate.MANAGEMENT, BroadcastApprovalStatus.CLEARED, cleared_at=NOW),
    ]
    assert find_bottleneck_gate(gates) is None


async def _make_approved_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Escalation Test Source {uuid4()}",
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
        external_id=f"escalation-item-{uuid4()}",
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
        status=ShowBriefStatus.APPROVED,
        created_by="test-user",
    )
    db_session.add(brief)
    await db_session.commit()
    return brief


@pytest.fixture(autouse=True)
def _isolate_recipients(monkeypatch):
    monkeypatch.setattr(settings, "notification_recipients", {})
    yield


@pytest.mark.asyncio
async def test_escalates_a_gate_pending_past_the_threshold(db_session, monkeypatch) -> None:
    settings.notification_recipients = {"legal_team": RoleContact(email="legal@politikos.in")}
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    brief = await _make_approved_brief(db_session)
    gates = await start_broadcast_approval_workflow(db_session, brief)
    await db_session.commit()
    email_calls.clear()  # drop the "gate submitted" notification from start()

    # Backdate the legal gate's created_at past the 48h threshold.
    legal_gate = next(g for g in gates if g.gate is BroadcastGate.LEGAL)
    legal_gate.created_at = NOW - timedelta(hours=50)
    await db_session.commit()

    escalated = await escalate_overdue_gates(db_session, now=NOW, threshold_hours=48)
    await db_session.commit()

    assert [g.gate for g in escalated] == [BroadcastGate.LEGAL]
    assert legal_gate.escalated_at == NOW
    assert len(email_calls) == 1
    assert "legal" in email_calls[0]["subject"]
    assert "50" in email_calls[0]["body"]


@pytest.mark.asyncio
async def test_gate_not_yet_past_threshold_is_not_escalated(db_session, monkeypatch) -> None:
    settings.notification_recipients = {"legal_team": RoleContact(email="legal@politikos.in")}
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    brief = await _make_approved_brief(db_session)
    gates = await start_broadcast_approval_workflow(db_session, brief)
    await db_session.commit()
    email_calls.clear()  # drop the "gate submitted" notification from start()

    legal_gate = next(g for g in gates if g.gate is BroadcastGate.LEGAL)
    legal_gate.created_at = NOW - timedelta(hours=10)
    await db_session.commit()

    escalated = await escalate_overdue_gates(db_session, now=NOW, threshold_hours=48)

    assert escalated == []
    assert email_calls == []


@pytest.mark.asyncio
async def test_already_escalated_gate_is_not_escalated_twice(db_session, monkeypatch) -> None:
    settings.notification_recipients = {"legal_team": RoleContact(email="legal@politikos.in")}
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    brief = await _make_approved_brief(db_session)
    gates = await start_broadcast_approval_workflow(db_session, brief)
    await db_session.commit()
    email_calls.clear()  # drop the "gate submitted" notification from start()

    legal_gate = next(g for g in gates if g.gate is BroadcastGate.LEGAL)
    legal_gate.created_at = NOW - timedelta(hours=50)
    await db_session.commit()

    first_run = await escalate_overdue_gates(db_session, now=NOW, threshold_hours=48)
    await db_session.commit()
    assert len(first_run) == 1
    assert len(email_calls) == 1

    second_run = await escalate_overdue_gates(
        db_session, now=NOW + timedelta(hours=1), threshold_hours=48
    )
    assert second_run == []
    assert len(email_calls) == 1  # no second notification for the same gate


@pytest.mark.asyncio
async def test_escalation_follows_the_bottleneck_after_a_gate_clears(
    db_session, monkeypatch
) -> None:
    settings.notification_recipients = {
        "legal_team": RoleContact(email="legal@politikos.in"),
        "executive_producer": RoleContact(email="ep@politikos.in"),
    }
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    brief = await _make_approved_brief(db_session)
    gates = await start_broadcast_approval_workflow(db_session, brief)
    await db_session.commit()

    legal_gate = next(g for g in gates if g.gate is BroadcastGate.LEGAL)
    legal_gate.created_at = NOW - timedelta(hours=50)
    await db_session.commit()

    email_calls.clear()  # drop the "gate submitted" notification from start()
    cleared = await clear_gate(db_session, brief, BroadcastGate.LEGAL, actor_sub="legal-1")
    cleared.cleared_at = NOW - timedelta(hours=49)
    await db_session.commit()
    email_calls.clear()  # drop the "next gate submitted" hand-off notification

    escalated = await escalate_overdue_gates(db_session, now=NOW, threshold_hours=48)
    await db_session.commit()

    assert [g.gate for g in escalated] == [BroadcastGate.EDITORIAL]
    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "ep@politikos.in"
