import enum

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class SourceType(str, enum.Enum):
    X = "x"
    RSS = "rss"
    NEWS_API = "news_api"
    YOUTUBE = "youtube"
    MANUAL = "manual"


class IntelligenceSource(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "intelligence_source"

    name: Mapped[str] = mapped_column(String, nullable=False)
    type: Mapped[SourceType] = mapped_column(
        Enum(
            SourceType,
            name="source_type",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    url: Mapped[str | None] = mapped_column(String, nullable=True)
    language: Mapped[str] = mapped_column(String, nullable=False)
    region: Mapped[str] = mapped_column(String, nullable=False)
    reliability_grade: Mapped[str] = mapped_column(String, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
