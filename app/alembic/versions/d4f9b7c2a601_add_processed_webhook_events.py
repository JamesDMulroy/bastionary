"""add processed webhook events

Revision ID: d4f9b7c2a601
Revises: fc3eb3cae2c9
Create Date: 2026-06-02 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4f9b7c2a601"
down_revision: Union[str, None] = "fc3eb3cae2c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "processed_webhook_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("event_id", sa.String(length=255), nullable=False),
        sa.Column("processed_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "event_id", name="uq_processed_webhook_events_provider_event"),
    )
    op.create_index(
        op.f("ix_processed_webhook_events_provider"),
        "processed_webhook_events",
        ["provider"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_processed_webhook_events_provider"), table_name="processed_webhook_events")
    op.drop_table("processed_webhook_events")
