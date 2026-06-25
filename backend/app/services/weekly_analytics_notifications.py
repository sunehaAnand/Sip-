import logging
from datetime import date

from app.core.config import RoleContact, settings
from app.integrations import f2_notifications
from app.models.weekly_analytics_report import WeeklyAnalyticsReport

logger = logging.getLogger("sip.weekly_analytics_notifications")


def _format_body(week_start: date, report: WeeklyAnalyticsReport) -> str:
    lines = [f"Weekly performance digest for the week of {week_start.isoformat()}.", ""]

    lines.append("Top shows:")
    for entry in report.top_shows:
        lines.append(f"  - {entry['title']} ({entry['topic']}): reach {entry['total_reach']}")
    if not report.top_shows:
        lines.append("  (no shows published this week)")

    lines.append("")
    lines.append("Top topics:")
    for entry in report.top_topics:
        lines.append(f"  - {entry['topic']}: total reach {entry['total_reach']}")

    if report.underperformers:
        lines.append("")
        lines.append("Underperformers (below half the week's average reach):")
        for entry in report.underperformers:
            lines.append(
                f"  - {entry['title']}: reach {entry['total_reach']} "
                f"(week average {entry['average_reach']})"
            )

    return "\n".join(lines)


async def notify_weekly_report(week_start: date, report: WeeklyAnalyticsReport) -> None:
    """Best-effort, same as every other F2 notifier in this codebase: a
    notification failure must never block report generation.
    """
    contact: RoleContact | None = settings.notification_recipients.get("analytics_lead")
    if contact is None or not contact.email:
        logger.info("No notification recipient configured for role analytics_lead; skipping")
        return

    subject = f"Weekly show performance digest — week of {week_start.isoformat()}"
    if report.underperformers:
        subject += f" ({len(report.underperformers)} underperformer(s) flagged)"

    try:
        await f2_notifications.send_email(
            to_email=contact.email, subject=subject, body=_format_body(week_start, report)
        )
    except Exception:
        logger.exception("Failed to send weekly analytics digest email")
