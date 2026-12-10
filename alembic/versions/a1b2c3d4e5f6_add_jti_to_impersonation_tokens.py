"""add jti column to impersonation_tokens

Revision ID: a1b2c3d4e5f6
Revises: f3a8b9c2d1e0
Create Date: 2026-04-24 08:15:00.000000

Per bfhc2 loop-01 Step B2 P0-4: the impersonation JWT validation patch
added a `jti` field to ImpersonationToken to bind the issued JWT to a
specific DB row. Existing rows predating the patch have jti=NULL; the
middleware tolerates NULL for backward compatibility but new tokens
must carry a jti.

This migration adds the column nullable=True so existing rows remain
valid. A future migration can enforce NOT NULL after all live
impersonation tokens (1-hour TTL) have naturally expired.

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'f3a8b9c2d1e0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
    """Portable column-existence check; works on PostgreSQL + SQLite."""
    conn = op.get_bind()
    dialect = conn.dialect.name
    if dialect == "postgresql":
        result = conn.execute(
            sa.text(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_name=:t AND column_name=:c"
            ),
            {"t": table, "c": column},
        )
        return result.fetchone() is not None
    # SQLite fallback via PRAGMA
    result = conn.execute(sa.text(f"PRAGMA table_info({table})"))
    return any(row[1] == column for row in result.fetchall())


def _table_exists(table: str) -> bool:
    conn = op.get_bind()
    dialect = conn.dialect.name
    if dialect == "postgresql":
        result = conn.execute(
            sa.text("SELECT 1 FROM information_schema.tables WHERE table_name=:t"),
            {"t": table},
        )
        return result.fetchone() is not None
    result = conn.execute(
        sa.text("SELECT name FROM sqlite_master WHERE type='table' AND name=:t"),
        {"t": table},
    )
    return result.fetchone() is not None


def upgrade() -> None:
    # Skip gracefully if the table doesn't exist yet (fresh install may
    # create it via Base.metadata.create_all on startup before alembic runs).
    if not _table_exists("impersonation_tokens"):
        return

    if not _column_exists("impersonation_tokens", "jti"):
        op.add_column(
            "impersonation_tokens",
            sa.Column("jti", sa.String(64), nullable=True),
        )


def downgrade() -> None:
    # SQLite has historically poor ALTER TABLE DROP COLUMN support; fall
    # back to Alembic's batch mode which recreates the table.
    if _column_exists("impersonation_tokens", "jti"):
        with op.batch_alter_table("impersonation_tokens") as batch:
            batch.drop_column("jti")
