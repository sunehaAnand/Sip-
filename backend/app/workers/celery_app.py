from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "sip",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.daily_report_task", "app.workers.trend_dashboard_task"],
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
}
