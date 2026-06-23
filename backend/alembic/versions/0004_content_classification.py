"""create content_classification table

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-23

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

sentiment_enum = sa.Enum("positive", "neutral", "negative", name="sentiment", schema="sip")


def upgrade() -> None:
    op.create_table(
        "content_classification",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "content_item_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.content_item.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("sentiment", sentiment_enum, nullable=False),
        sa.Column("relevance_score", sa.Integer(), nullable=False),
        sa.Column("classified_at", sa.DateTime(timezone=True), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("content_classification", schema="sip")
    sentiment_enum.drop(op.get_bind(), checkfirst=False)
