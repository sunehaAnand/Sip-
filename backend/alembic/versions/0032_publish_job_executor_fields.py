"""add executor fields to publish_job

Revision ID: 0032
Revises: 0031
Create Date: 2026-06-25

"""
import sqlalchemy as sa

from alembic import op

revision = "0032"
down_revision = "0031"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("publish_job", sa.Column("external_ref", sa.String(), nullable=True), schema="sip")
    op.add_column(
        "publish_job",
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        schema="sip",
    )
    op.add_column("publish_job", sa.Column("last_error", sa.Text(), nullable=True), schema="sip")


def downgrade() -> None:
    op.drop_column("publish_job", "last_error", schema="sip")
    op.drop_column("publish_job", "retry_count", schema="sip")
    op.drop_column("publish_job", "external_ref", schema="sip")
