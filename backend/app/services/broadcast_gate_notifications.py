import logging

from app.core.config import RoleContact, settings
from app.integrations import f2_notifications
from app.models.broadcast_approval import BroadcastGate
from app.models.show_brief import ShowBrief

logger = logging.getLogger("sip.broadcast_gate_notifications")

# Same gap as M06 (ApprovalStage.EDITORIAL/MANAGEMENT both -> executive_producer):
# CLAUDE.md's role table has no separate "management" role for M10 either.
_GATE_ROLE: dict[BroadcastGate, str] = {
    BroadcastGate.LEGAL: "legal_team",
    BroadcastGate.EDITORIAL: "executive_producer",
    BroadcastGate.MANAGEMENT: "executive_producer",
}


def _recipient_for_role(role: str) -> RoleContact | None:
    return settings.notification_recipients.get(role)


async def _send_to_role(
    role: str, *, subject: str, body: str, template_id: str, template_params: dict[str, str]
) -> None:
    """Best-effort, same as approval_notifications: a notification failure
    must never block the broadcast gate transaction it's attached to.
    """
    contact = _recipient_for_role(role)
    if contact is None:
        logger.info("No notification recipient configured for role %s; skipping", role)
        return

    if contact.email:
        try:
            await f2_notifications.send_email(to_email=contact.email, subject=subject, body=body)
        except Exception:
            logger.exception("Failed to send broadcast gate email to role %s", role)

    if contact.whatsapp_phone and template_id:
        try:
            await f2_notifications.send_whatsapp(
                to_phone=contact.whatsapp_phone,
                template_id=template_id,
                template_params=template_params,
            )
        except Exception:
            logger.exception("Failed to send broadcast gate WhatsApp message to role %s", role)


async def notify_gate_submitted(show_brief: ShowBrief, gate: BroadcastGate) -> None:
    """A gate just became actionable — tell whoever owns that gate's role."""
    role = _GATE_ROLE[gate]
    await _send_to_role(
        role,
        subject=f"Show awaiting {gate.value} broadcast clearance: {show_brief.title}",
        body=(
            f'"{show_brief.title}" (episode {show_brief.episode_number}) is awaiting '
            f"your {gate.value} broadcast clearance."
        ),
        template_id=settings.whatsapp_template_id_broadcast_gate_submitted,
        template_params={"title": show_brief.title, "gate": gate.value},
    )


async def notify_gate_cleared(
    show_brief: ShowBrief, gate: BroadcastGate, next_gate: BroadcastGate | None
) -> None:
    """Either hand off to the next gate's owner, or tell executive_producer
    (the role that owns broadcast sign-off end to end) it cleared all 3 gates.
    """
    if next_gate is not None:
        await notify_gate_submitted(show_brief, next_gate)
        return

    await _send_to_role(
        "executive_producer",
        subject=f"Show fully cleared for broadcast: {show_brief.title}",
        body=(
            f'"{show_brief.title}" (episode {show_brief.episode_number}) has cleared '
            "all 3 broadcast gates."
        ),
        template_id=settings.whatsapp_template_id_broadcast_gate_cleared,
        template_params={"title": show_brief.title, "gate": gate.value},
    )


async def notify_gate_rejected(show_brief: ShowBrief, gate: BroadcastGate) -> None:
    """Rejection halts the gate sequence — tell executive_producer why,
    since they own broadcast sign-off end to end and need to decide what
    happens next (rework, reshoot, or pull the episode).
    """
    await _send_to_role(
        "executive_producer",
        subject=f"Show rejected at {gate.value} broadcast gate: {show_brief.title}",
        body=(
            f'"{show_brief.title}" (episode {show_brief.episode_number}) was rejected at '
            f"the {gate.value} broadcast gate."
        ),
        template_id=settings.whatsapp_template_id_broadcast_gate_rejected,
        template_params={"title": show_brief.title, "gate": gate.value},
    )


async def notify_gate_escalated(
    show_brief: ShowBrief, gate: BroadcastGate, hours_pending: int
) -> None:
    """SLA breach alert (POL-SIP-049) — tells the same role that owns the
    gate, since they're the one who's been sitting on it.
    """
    role = _GATE_ROLE[gate]
    await _send_to_role(
        role,
        subject=f"ESCALATION: {gate.value} broadcast gate overdue: {show_brief.title}",
        body=(
            f'"{show_brief.title}" (episode {show_brief.episode_number}) has been waiting '
            f"on your {gate.value} broadcast clearance for over {hours_pending} hours."
        ),
        template_id=settings.whatsapp_template_id_broadcast_gate_escalated,
        template_params={"title": show_brief.title, "gate": gate.value},
    )
