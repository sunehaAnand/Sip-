from celery.schedules import crontab

from app.workers.celery_app import celery_app


def test_beat_schedule_runs_daily_report_at_7am_ist() -> None:
    assert celery_app.conf.timezone == "Asia/Kolkata"

    entry = celery_app.conf.beat_schedule["generate-daily-intelligence-report"]
    assert entry["task"] == "app.workers.daily_report_task.generate_daily_report_task"

    schedule = entry["schedule"]
    assert isinstance(schedule, crontab)
    assert schedule.hour == {7}
    assert schedule.minute == {0}


def test_beat_schedule_runs_trend_dashboard_after_daily_report() -> None:
    entry = celery_app.conf.beat_schedule["generate-trend-dashboard"]
    assert entry["task"] == "app.workers.trend_dashboard_task.generate_trend_dashboard_task"

    schedule = entry["schedule"]
    assert isinstance(schedule, crontab)
    assert schedule.hour == {7}
    assert schedule.minute == {30}
