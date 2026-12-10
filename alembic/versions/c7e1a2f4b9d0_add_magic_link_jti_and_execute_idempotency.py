"""add magic_link_used_jti and execute_idempotency_keys tables

Creates two tables that move replay-protection state out of process-local memory
so it works under multi-worker gunicorn and survives restarts:

* ``magic_link_used_jti`` — consumed magic-link token JTIs. A used magic link's
  jti is INSERTed on consume; a replay loses the primary-key race and is
  rejected (previously an in-memory dict, so a used link was replayable on
  another worker).
* ``execute_idempotency_keys`` — DB-backed Idempotency-Key replay store for
  POST /execute keyed by (idempotency_key, scope, command), storing the
  response JSON. A retry that lands on another worker now replays instead of
  re-dispatching (previously an in-memory per-worker dict).

Both creates are guarded by an inspector check so the migration is safe on a DB
where create_all already built the table (dev), and chains to the current head.

Revision ID: c7e1a2f4b9d0
Revises: b4d7e91a0c33
Create Date: 2026-06-05 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "c7e1a2f4b9d0"
down_revision: Union[str, None] = "b4d7e91a0c33"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def _has_table(name: str) -> bool:
    bind = op.get_bind()
    return name in inspect(bind).get_table_names()

def upgrade() -> None:
    if not _has_table("magic_link_used_jti"):
        op.create_table(
            "magic_link_used_jti",
            sa.Column("jti", sa.String(length=255), nullable=False),
            sa.Column("expires_epoch", sa.Float(), nullable=False),
            sa.Column("used_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.PrimaryKeyConstraint("jti")
        )
    if not _has_table("execute_idempotency_keys"):
        op.create_table(
            "execute_idempotency_keys",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("idempotency_key", sa.String(length=255), nullable=False),
            sa.Column("scope", sa.String(length=255), nullable=False),
            sa.Column("command", sa.String(length=128), nullable=False),
            sa.Column("response_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "idempotency_key", "scope", "command",
                name="uq_execute_idempotency_key_scope_command"
            )
        )

def downgrade() -> None:
    if _has_table("execute_idempotency_keys"):
        op.drop_table("execute_idempotency_keys")
    if _has_table("magic_link_used_jti"):
        op.drop_table("magic_link_used_jti")
