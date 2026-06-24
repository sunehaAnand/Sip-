import logging

from app.core.config import RoleContact, settings
from app.integrations import f2_notifications
from app.models.show_approval import ApprovalStage
from app.models.show_brief import ShowBrief

logger = logging.getLogger("sip.approval_notifications")

_STAGE_ROLE: dict[ApprovalStage, str] = {
    ApprovalStage.CONTENT: "content_lead",
    ApprovalStage.EDITORIAL: "executive_producer",
    ApprovalStage.MANAGEMENT: "executive_producer",
}


def _recipient_for_role(role: str) -> RoleContact | None:
    return settings.notification_recipients.get(role)


async def _send_to_role(
    role: str, *, subject: str, body: str, template_id: str, template_params: dict[str, str]
) -> None:
    """Best-effort: a notification failure must never block the approval
    transaction it's attached to, so every send is logged, not raised.
    """
    contact = _recipient_for_role(role)
    if contact is None:
        logger.info("No notification recipient configured for role %s; skipping", role)
        return

    if contact.email:
        try:
            await f2_notifications.send_email(to_email=contact.email, subject=subject, body=body)
        except Exception:
            logger.exception("Failed to send approval email to role %s", role)

    if contact.whatsapp_phone and template_id:
        try:
            await f2_notifications.send_whatsapp(
                to_phone=contact.whatsapp_phone,
                template_id=template_id,
                template_params=template_params,
            )
        except Exception:
            logger.exception("Failed to send approval WhatsApp message to role %s", role)


async def notify_stage_submitted(show_brief: ShowBrief, stage: ApprovalStage) -> None:
    """A stage just became actionable — tell whoever owns that stage's role."""
    role = _STAGE_ROLE[stage]
    await _send_to_role(
        role,
        subject=f"Show brief awaiting {stage.value} approval: {show_brief.title}",
        body=(
            f'"{show_brief.title}" (episode {show_brief.episode_number}) is awaiting '
            f"your {stage.value} approval."
        ),
        template_id=settings.whatsapp_template_id_stage_submitted,
        template_params={"title": show_brief.title, "stage": stage.value},
    )


async def notify_stage_approved(
    show_brief: ShowBrief, stage: ApprovalStage, next_stage: ApprovalStage | None
) -> None:
    """Either hand off to the next stage's approver, or tell the brief
    owner role it cleared all stages.
    """
    if next_stage is not None:
        await notify_stage_submitted(show_brief, next_stage)
        return

    await _send_to_role(
        "content_lead",
        subject=f"Show brief fully approved: {show_brief.title}",
        body=(
            f'"{show_brief.title}" (episode {show_brief.episode_number}) has cleared '
            "all 3 approval stages."
        ),
        template_id=settings.whatsapp_template_id_stage_approved,
        template_params={"title": show_brief.title, "stage": stage.value},
    )


async def notify_stage_rejected(show_brief: ShowBrief, stage: ApprovalStage) -> None:
    """Rejection halts the pipeline — tell the brief owner role why."""
    await _send_to_role(
        "content_lead",
        subject=f"Show brief rejected at {stage.value} stage: {show_brief.title}",
        body=(
            f'"{show_brief.title}" (episode {show_brief.episode_number}) was rejected at '
            f"the {stage.value} stage."
        ),
        template_id=settings.whatsapp_template_id_stage_rejected,
        template_params={"title": show_brief.title, "stage": stage.value},
    )
