"""add_hot_path_indexes_sessions_apikeys

Revision ID: 5f8d451b5894
Revises: 3cf79ba0f407
Create Date: 2026-06-09 22:13:08.292430

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5f8d451b5894'
down_revision: Union[str, None] = '3cf79ba0f407'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Hot-path indexes (perf audit). sessions.refresh_token_hash is filtered on
    # EVERY token refresh/logout, and api_keys.key_prefix on every API-key auth —
    # both were full scans. NOTE: on a large prod sessions table prefer
    # CREATE INDEX CONCURRENTLY (run out-of-band) to avoid a write lock; these
    # plain creates match the project's existing migration convention and are fine
    # at current scale.
    op.create_index("ix_sessions_refresh_token_hash", "sessions", ["refresh_token_hash"])
    op.create_index("ix_api_keys_key_prefix", "api_keys", ["key_prefix"])


def downgrade() -> None:
    op.drop_index("ix_api_keys_key_prefix", table_name="api_keys")
    op.drop_index("ix_sessions_refresh_token_hash", table_name="sessions")
