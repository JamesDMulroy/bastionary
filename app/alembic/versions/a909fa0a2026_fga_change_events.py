"""FGA change events (merge plan W8).

fga_change_events records one row per tuple write, delete or expiry sweep and
per model put or rollback, in the same transaction as the change. Its seq is
the consistency token handed back to clients and the cursor of GET
/fga/changes. The create step checks first, so the revision is safe on a
database built by create_all.

Revision ID: a909fa0a2026
Revises: a908fa0a2026
Create Date: 2026-12-27 18:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "a909fa0a2026"
down_revision: Union[str, None] = "a908fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLE = "fga_change_events"
_INDEXES = (("ix_fga_change_events_ts", "ts"),
            ("ix_fga_change_events_namespace", "namespace"))


def upgrade() -> None:
    insp = inspect(op.get_bind())
    if _TABLE not in insp.get_table_names():
        op.create_table(
            _TABLE,
            sa.Column("seq", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("ts", sa.DateTime(), nullable=False),
            sa.Column("namespace", sa.String(128), nullable=False),
            sa.Column("entity", sa.String(32), nullable=False),
            sa.Column("op", sa.String(32), nullable=False),
            sa.Column("target", sa.String(512), nullable=True),
            sa.Column("actor", sa.String(36), nullable=True),
        )
    existing = {i["name"] for i in inspect(op.get_bind()).get_indexes(_TABLE)}
    for name, column in _INDEXES:
        if name not in existing:
            op.create_index(name, _TABLE, [column])


def downgrade() -> None:
    if _TABLE in inspect(op.get_bind()).get_table_names():
        op.drop_table(_TABLE)
