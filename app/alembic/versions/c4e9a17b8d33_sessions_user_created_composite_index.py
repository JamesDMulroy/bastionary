"""composite (user_id, created_at) index on sessions (NXT-37)

Backs session_service.list_sessions' hot "a user's sessions, newest first"
ordered slice so it is served from the index instead of a filter+sort over all
of the user's (incl. revoked) sessions.

Revision ID: c4e9a17b8d33
Revises: b7e1c9a4d2f8
Create Date: 2026-06-13
"""
from typing import Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4e9a17b8d33"
down_revision: Union[str, None] = "b7e1c9a4d2f8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_sessions_user_id_created_at", "sessions", ["user_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_sessions_user_id_created_at", table_name="sessions")
