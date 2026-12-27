"""One trial licence per user and app, enforced by a partial unique index.

TRIAL.CREATE checks for an existing trial first; this index closes the race
where two requests pass that check at once. The step checks first, so the
revision is safe to run twice and on a database built by create_all.

Revision ID: a913fa0a2026
Revises: a911fa0a2026
Create Date: 2026-12-28 01:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "a913fa0a2026"
down_revision: Union[str, None] = "a911fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLE, _INDEX = "licenses", "uq_licenses_one_trial"


def _exists() -> bool:
    return _INDEX in {i["name"] for i in inspect(op.get_bind()).get_indexes(_TABLE)}


def upgrade() -> None:
    if not _exists():
        op.create_index(_INDEX, _TABLE, ["app_id", "user_id"], unique=True,
                        postgresql_where=sa.text("is_trial"), sqlite_where=sa.text("is_trial"))


def downgrade() -> None:
    if _exists():
        op.drop_index(_INDEX, table_name=_TABLE)
