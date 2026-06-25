from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class WeeklyAnalyticsReport(Base, UUIDPrimaryKeyMixin):
    """M13 weekly analytics dashboard (CLAUDE.md §6: "Post-show performance
    insights... flag format/topic/guest patterns"). Same shape as M01's
    DailyIntelligenceReport — one upserted row per period, JSON-blob
    rankings rather than separate normalized tables, since these are
    read-mostly digest snapshots, not entities other rows reference.

    Scoped to shows whose PublishJob.published_at falls in
    [week_start_date, week_start_date + 7 days) — a "weekly" review of
    what published that week, not a rolling all-time leaderboard.
    "Underperformer" is a deterministic rule (CLAUDE.md §6: "anything
    deterministic... a database query is faster and more reliable" is
    explicitly NOT an AI use case here) — see
    app/services/weekly_analytics.py for the exact threshold.
    """

    __tablename__ = "weekly_analytics_report"

    week_start_date: Mapped[date] = mapped_column(Date, nullable=False, unique=True)
    # [{"show_brief_id": str, "title": str, "topic": str, "total_reach": int}, ...]
    top_shows: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    # [{"topic": str, "total_reach": int}, ...]
    top_topics: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    # [{"show_brief_id": str, "title": str, "total_reach": int, "average_reach": int}, ...]
    underperformers: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
