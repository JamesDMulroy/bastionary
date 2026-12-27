"""History of stored FGA models (merge plan W5).

fga_model_versions keeps one immutable row each time an admin stores or rolls
back a namespace's authorization model: the DSL, the JSON form, who did it and
an optional note. The create step checks first, so the revision is safe on a
database built by create_all.

Revision ID: a908fa0a2026
Revises: a907fa0a2026
Create Date: 2026-12-27 14:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "a908fa0a2026"
down_revision: Union[str, None] = "a907fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLE = "fga_model_versions"
_INDEXES = (("ix_fga_model_versions_namespace", "namespace"),
            ("ix_fga_model_versions_created_at", "created_at"))


def upgrade() -> None:
    insp = inspect(op.get_bind())
    if _TABLE not in insp.get_table_names():
        op.create_table(
            _TABLE,
            sa.Column("seq", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("namespace", sa.String(128), nullable=False),
            sa.Column("dsl_text", sa.Text(), nullable=False),
            sa.Column("model_json", sa.Text(), nullable=False),
            sa.Column("created_by", sa.String(36), nullable=True),
            sa.Column("notes", sa.String(512), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
    existing = {i["name"] for i in inspect(op.get_bind()).get_indexes(_TABLE)}
    for name, column in _INDEXES:
        if name not in existing:
            op.create_index(name, _TABLE, [column])


def downgrade() -> None:
    if _TABLE in inspect(op.get_bind()).get_table_names():
        op.drop_table(_TABLE)
