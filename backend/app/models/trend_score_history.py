from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class TrendScoreHistory(Base, UUIDPrimaryKeyMixin):
    """Daily snapshot of the top-20 trending topics (M03 trend dashboard).

    One row per day, upserted — keeps a history of how trending topics moved
    day over day, distinct from TrendScore (the latest per-item score).
    """

    __tablename__ = "trend_score_history"

    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False, unique=True)
    # [{"topic": str, "decayed_score": int, "item_count": int}, ...] ranked desc
    top_topics: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
