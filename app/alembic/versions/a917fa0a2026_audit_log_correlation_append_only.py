"""audit_log: correlation and target columns, append-only trigger

Revision ID: a917fa0a2026
Revises: a916fa0a2026

Adds correlation_id (the request id), target_type and target_id to
audit_log, and a trigger that refuses any change to an entry once its
integrity_hash is set, and refuses TRUNCATE. Deleting old entries stays
allowed for the retention and archive jobs. The SQL matches models/audit.py.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a917fa0a2026"
down_revision: Union[str, None] = "a916fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(bind) -> set[str]:
    return {c["name"] for c in sa.inspect(bind).get_columns("audit_log")}


def upgrade() -> None:
    from models.audit import AUDIT_LOG_PG_FUNCTION, AUDIT_LOG_PG_TRIGGERS, AUDIT_LOG_SQLITE_TRIGGER

    bind = op.get_bind()
    if not sa.inspect(bind).has_table("audit_log"):
        return
    have = _columns(bind)
    with op.batch_alter_table("audit_log") as batch:
        if "correlation_id" not in have:
            batch.add_column(sa.Column("correlation_id", sa.String(36), nullable=True))
        if "target_type" not in have:
            batch.add_column(sa.Column("target_type", sa.String(64), nullable=True))
        if "target_id" not in have:
            batch.add_column(sa.Column("target_id", sa.String(64), nullable=True))
    indexes = {i["name"] for i in sa.inspect(bind).get_indexes("audit_log")}
    for name in ("correlation_id", "target_id"):
        if f"ix_audit_log_{name}" not in indexes:
            op.create_index(f"ix_audit_log_{name}", "audit_log", [name])
    dialect = bind.dialect.name
    if dialect == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS audit_log_sealed_no_update")
        op.execute(AUDIT_LOG_SQLITE_TRIGGER)
    elif dialect == "postgresql":
        op.execute(AUDIT_LOG_PG_FUNCTION)
        op.execute("DROP TRIGGER IF EXISTS audit_log_sealed_no_update ON audit_log")
        op.execute("DROP TRIGGER IF EXISTS audit_log_no_truncate ON audit_log")
        for ddl in AUDIT_LOG_PG_TRIGGERS:
            op.execute(ddl)


def downgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("audit_log"):
        return
    if bind.dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS audit_log_sealed_no_update ON audit_log")
        op.execute("DROP TRIGGER IF EXISTS audit_log_no_truncate ON audit_log")
        op.execute("DROP FUNCTION IF EXISTS audit_log_reject_mutation()")
    else:
        op.execute("DROP TRIGGER IF EXISTS audit_log_sealed_no_update")
    for name in ("correlation_id", "target_id"):
        op.drop_index(f"ix_audit_log_{name}", table_name="audit_log")
    with op.batch_alter_table("audit_log") as batch:
        for name in ("target_id", "target_type", "correlation_id"):
            batch.drop_column(name)
