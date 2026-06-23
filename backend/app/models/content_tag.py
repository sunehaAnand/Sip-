import uuid

from sqlalchemy import ARRAY, Enum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.content_classification import Sentiment


class ContentTag(Base, UUIDPrimaryKeyMixin):
    """Full M02 classification taxonomy for a ContentItem (CLAUDE.md §4/§6).

    One row per item, upserted as classification improves — distinct from the
    narrower ContentClassification table (POL-SIP-013's v1 prompt output).
    """

    __tablename__ = "content_tag"

    item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sip.content_item.id"),
        nullable=False,
        unique=True,
    )
    topic: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String, nullable=False)
    keywords: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    sentiment: Mapped[Sentiment] = mapped_column(
        Enum(
            Sentiment,
            name="sentiment",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    target_audience: Mapped[str] = mapped_column(String, nullable=False)
    complexity: Mapped[str] = mapped_column(String, nullable=False)
    evergreen_score: Mapped[int] = mapped_column(Integer, nullable=False)
    show_suitability_score: Mapped[int] = mapped_column(Integer, nullable=False)
