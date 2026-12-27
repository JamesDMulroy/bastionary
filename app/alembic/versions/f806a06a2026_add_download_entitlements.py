"""Add download_entitlements (licensed downloads for product sites).

Created only when missing, so the revision is safe on a database built by the
migration chain and on one built by create_all.

Revision ID: f806a06a2026
Revises: f705a05a2026
Create Date: 2026-12-26 18:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "f806a06a2026"
down_revision: Union[str, None] = "f705a05a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "download_entitlements" in set(inspect(op.get_bind()).get_table_names()):
        return
    op.create_table(
        "download_entitlements",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("checkout_session_id", sa.String(255), nullable=True, unique=True),
        sa.Column("token_hash", sa.String(64), nullable=True, unique=True),
        sa.Column("product_slug", sa.String(128), nullable=False),
        sa.Column("license_id", sa.String(36), sa.ForeignKey("licenses.id"), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("redemption_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_download_entitlements_license_id", "download_entitlements", ["license_id"])


def downgrade() -> None:
    op.drop_index("ix_download_entitlements_license_id", table_name="download_entitlements")
    op.drop_table("download_entitlements")
