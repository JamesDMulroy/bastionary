"""FGA decision log (merge plan W10).

fga_decision_logs records one row per authorization decision: namespace,
subject, action, resource, the outcome, the rule that matched, who asked
(user or API key) and how long it took. Request context and attributes are
never stored. Rows older than the retention window are pruned. The create
step checks first, so the revision is safe on a database built by create_all.

Revision ID: a910fa0a2026
Revises: a909fa0a2026
Create Date: 2026-12-27 21:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "a910fa0a2026"
down_revision: Union[str, None] = "a909fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLE = "fga_decision_logs"
_INDEXES = (("ix_fga_decision_logs_ts", "ts"),
            ("ix_fga_decision_logs_namespace", "namespace"))


def upgrade() -> None:
    insp = inspect(op.get_bind())
    if _TABLE not in insp.get_table_names():
        op.create_table(
            _TABLE,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("ts", sa.DateTime(), nullable=False),
            sa.Column("namespace", sa.String(128), nullable=False),
            sa.Column("subject", sa.String(512), nullable=False),
            sa.Column("action", sa.String(128), nullable=False),
            sa.Column("resource", sa.String(512), nullable=False),
            sa.Column("allowed", sa.Boolean(), nullable=False),
            sa.Column("matched_by", sa.String(256), nullable=True),
            sa.Column("reason", sa.String(512), nullable=True),
            sa.Column("actor", sa.String(36), nullable=True),
            sa.Column("api_key_id", sa.String(36), nullable=True),
            sa.Column("latency_ms", sa.Float(), nullable=True),
        )
    existing = {i["name"] for i in inspect(op.get_bind()).get_indexes(_TABLE)}
    for name, column in _INDEXES:
        if name not in existing:
            op.create_index(name, _TABLE, [column])


def downgrade() -> None:
    if _TABLE in inspect(op.get_bind()).get_table_names():
        op.drop_table(_TABLE)
