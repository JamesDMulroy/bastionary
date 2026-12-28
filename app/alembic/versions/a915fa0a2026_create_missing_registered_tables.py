"""create any registered table a create_all bootstrap left out

Revision ID: a915fa0a2026
Revises: a914fa0a2026

A fresh database is bootstrapped by create_all and stamped at the heads, so
the later migrations never run on it. Before register_models() existed, that
create_all saw only the models/ package and three service modules, so tables
defined in other service modules (auth_hooks, webauthn_credentials, fga_*,
...) were never created and sign-in failed. This creates every registered
table that is still missing. It only adds tables, and does nothing on a
database that already has them all.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a915fa0a2026"
down_revision: Union[str, None] = "a914fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from database import register_models

    metadata = register_models()
    bind = op.get_bind()
    existing = set(sa.inspect(bind).get_table_names())
    missing = [t for t in metadata.sorted_tables if t.name not in existing]
    if missing:
        metadata.create_all(bind, tables=missing, checkfirst=True)


def downgrade() -> None:
    # The tables belong to the current schema; dropping them would break the app.
    pass
