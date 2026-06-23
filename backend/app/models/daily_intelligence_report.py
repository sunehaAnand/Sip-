from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class DailyIntelligenceReport(Base, UUIDPrimaryKeyMixin):
    """M01 daily report: top-N topics aggregated from that day's ContentTags."""

    __tablename__ = "daily_intelligence_report"

    report_date: Mapped[date] = mapped_column(Date, nullable=False, unique=True)
    # [{"topic": str, "count": int}, ...] ordered by count descending
    top_topics: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
