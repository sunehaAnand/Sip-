from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "sip",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.workers.daily_report_task",
        "app.workers.trend_dashboard_task",
        "app.workers.broadcast_escalation_task",
    ],
)
celery_app.conf.timezone = "Asia/Kolkata"
celery_app.conf.beat_schedule = {
    "generate-daily-intelligence-report": {
        "task": "app.workers.daily_report_task.generate_daily_report_task",
        "schedule": crontab(hour=7, minute=0),
    },
    # 30 min after the M01 report so M03 trend scoring has the day's
    # classified/tagged items to rank.
    "generate-trend-dashboard": {
        "task": "app.workers.trend_dashboard_task.generate_trend_dashboard_task",
        "schedule": crontab(hour=7, minute=30),
    },
    # POL-SIP-049: 48h SLA check on broadcast gates. Hourly is frequent
    # enough that a breach is caught within an hour of crossing the
    # threshold, without being so frequent it's wasted work most runs.
    "escalate-overdue-broadcast-gates": {
        "task": "app.workers.broadcast_escalation_task.escalate_overdue_broadcast_gates_task",
        "schedule": crontab(minute=0),
    },
}
