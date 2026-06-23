"""create trend_score table

Revision ID: 0009
Revises: 0008
Create Date: 2026-06-23

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

longevity_type_enum = sa.Enum("1-day", "1-week", "evergreen", name="longevity_type", schema="sip")


def upgrade() -> None:
    op.create_table(
        "trend_score",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "item_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.content_item.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("search_volume_score", sa.Integer(), nullable=False),
        sa.Column("x_engagement_score", sa.Integer(), nullable=False),
        sa.Column("news_frequency_score", sa.Integer(), nullable=False),
        sa.Column("public_impact_score", sa.Integer(), nullable=False),
        sa.Column("national_importance_score", sa.Integer(), nullable=False),
        sa.Column("educational_value_score", sa.Integer(), nullable=True),
        sa.Column("longevity_type", longevity_type_enum, nullable=True),
        sa.Column("composite_score", sa.Integer(), nullable=False),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("trend_score", schema="sip")
    longevity_type_enum.drop(op.get_bind(), checkfirst=False)
