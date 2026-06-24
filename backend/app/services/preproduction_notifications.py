import logging

from app.core.config import settings
from app.integrations import f2_notifications
from app.models.crew_assignment import CrewAssignment
from app.models.guest_profile import GuestProfile
from app.models.show_brief import ShowBrief

logger = logging.getLogger("sip.preproduction_notifications")


async def _send_best_effort(
    *,
    email: str | None,
    whatsapp_phone: str | None,
    subject: str,
    body: str,
    template_id: str,
    template_params: dict[str, str],
) -> None:
    """Best-effort, same as approval_notifications: a notification failure
    must never block the action it's attached to.
    """
    if email:
        try:
            await f2_notifications.send_email(to_email=email, subject=subject, body=body)
        except Exception:
            logger.exception("Failed to send email to %s", email)

    if whatsapp_phone and template_id:
        try:
            await f2_notifications.send_whatsapp(
                to_phone=whatsapp_phone,
                template_id=template_id,
                template_params=template_params,
            )
        except Exception:
            logger.exception("Failed to send WhatsApp message to %s", whatsapp_phone)


def _split_contact(contact: str) -> tuple[str | None, str | None]:
    """CrewAssignment.crew_member_contact is a single free-text field (a
    deliberate POL-SIP-036 choice — one most-relevant contact per booking,
    not a permanent multi-channel profile like GuestProfile). "@" is a
    simple, reasonable signal for email vs. WhatsApp routing rather than
    adding another migration to an already-shipped table.
    """
    contact = contact.strip()
    if "@" in contact:
        return contact, None
    return None, contact


async def notify_crew_assigned(assignment: CrewAssignment) -> None:
    email, phone = _split_contact(assignment.crew_member_contact)
    role_label = assignment.role.value.replace("_", " ")
    await _send_best_effort(
        email=email,
        whatsapp_phone=phone,
        subject=f"Crew call: {role_label.title()} needed",
        body=(
            f"You're booked as {role_label} — call time {assignment.call_time}, "
            f"location {assignment.location}."
        ),
        template_id=settings.whatsapp_template_id_crew_assigned,
        template_params={
            "role": assignment.role.value,
            "call_time": str(assignment.call_time),
            "location": assignment.location,
        },
    )


async def notify_guest_confirmation_requested(guest: GuestProfile, show_brief: ShowBrief) -> None:
    await _send_best_effort(
        email=guest.email,
        whatsapp_phone=guest.whatsapp_phone,
        subject=f"Appearance confirmation requested: {show_brief.title}",
        body=(
            f'We would like to confirm your appearance on "{show_brief.title}" '
            f"(episode {show_brief.episode_number})."
        ),
        template_id=settings.whatsapp_template_id_guest_confirmation_requested,
        template_params={
            "title": show_brief.title,
            "episode": str(show_brief.episode_number),
        },
    )


async def notify_script_ready(show_brief: ShowBrief) -> None:
    """Script just reached `final` — tell whoever reviews/shoots it.
    anchor owns "script review" per CLAUDE.md's role table; production_manager
    owns M07 pre-production broadly.
    """
    for role in ("anchor", "production_manager"):
        contact = settings.notification_recipients.get(role)
        if contact is None:
            logger.info("No notification recipient configured for role %s; skipping", role)
            continue
        await _send_best_effort(
            email=contact.email,
            whatsapp_phone=contact.whatsapp_phone,
            subject=f"Script ready for shoot: {show_brief.title}",
            body=(
                f'The script for "{show_brief.title}" (episode {show_brief.episode_number}) '
                "has reached final."
            ),
            template_id=settings.whatsapp_template_id_script_ready,
            template_params={"title": show_brief.title},
        )
