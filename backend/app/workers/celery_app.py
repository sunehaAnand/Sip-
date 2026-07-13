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
        "app.workers.publish_executor_task",
        "app.workers.analytics_ingestion_task",
        "app.workers.weekly_analytics_task",
        "app.workers.content_ingestion_task",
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
    # POL-SIP-051: every 5 minutes is frequent enough that a SCHEDULED job
    # publishes within a few minutes of its scheduled_at, without hammering
    # the DB with a near-constant due-jobs scan.
    "dispatch-due-publish-jobs": {
        "task": "app.workers.publish_executor_task.dispatch_due_publish_jobs_task",
        "schedule": crontab(minute="*/5"),
    },
    # POL-SIP-056: daily is enough given CLAUDE.md §10's own framing that
    # this data "can lag by hours" anyway — no need to poll more often
    # than the analytics providers themselves refresh.
    "ingest-analytics": {
        "task": "app.workers.analytics_ingestion_task.ingest_analytics_task",
        "schedule": crontab(hour=8, minute=0),
    },
    # POL-SIP-057: Monday morning, after the weekend's ingestion runs have
    # had a chance to catch up — reports on the just-completed Mon-Sun week.
    "generate-weekly-analytics-report": {
        "task": "app.workers.weekly_analytics_task.generate_weekly_analytics_report_task",
        "schedule": crontab(day_of_week=1, hour=8, minute=30),
    },
    # M01 auto-fetch, requested directly (not a ticket default): RSS/NewsAPI
    # every 2h since both are reliable, key-having adapters today. X every
    # 15min matches its "near real-time" framing on the Data Bank UI, even
    # though it no-ops until SIP_X_API_BEARER_TOKEN is set.
    "ingest-rss-sources": {
        "task": "app.workers.content_ingestion_task.ingest_all_rss_task",
        "schedule": crontab(minute=0, hour="*/2"),
    },
    "ingest-news-api-sources": {
        "task": "app.workers.content_ingestion_task.ingest_all_news_api_task",
        "schedule": crontab(minute=0, hour="*/2"),
    },
    "ingest-x-sources": {
        "task": "app.workers.content_ingestion_task.ingest_all_x_task",
        "schedule": crontab(minute="*/15"),
    },
}
