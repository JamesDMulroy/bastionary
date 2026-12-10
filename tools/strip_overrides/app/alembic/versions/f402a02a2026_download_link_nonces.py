"""Add download_link_nonces.

One row per issued presigned download link (services.download_links); the
nonce is spent once by an atomic UPDATE, so a copied or replayed link is
refused even across workers.

Self-hosted edition: the upstream revision with this id also created two
tables for paid product sites, which this edition does not ship. Only the
download-link table is created here; the revision id is unchanged so the
alembic chain stays intact (installed by the export strip step).

The app's init_db create_all may already have built the table, so the create
(table and index) is guarded by an inspector check, and downgrade only drops
what exists.

Revision ID: f402a02a2026
Revises: f301a01a2026
Create Date: 2026-11-18 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "f402a02a2026"
down_revision: Union[str, None] = "f301a01a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    return name in inspect(op.get_bind()).get_table_names()


def _has_index(table: str, name: str) -> bool:
    return any(ix["name"] == name for ix in inspect(op.get_bind()).get_indexes(table))


def _ensure_index(name: str, table: str, columns: list[str]) -> None:
    if not _has_index(table, name):
        op.create_index(name, table, columns)


def upgrade() -> None:
    if not _has_table("download_link_nonces"):
        op.create_table(
            "download_link_nonces",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("nonce", sa.String(length=64), nullable=False),
            sa.Column("license_id", sa.String(length=36), sa.ForeignKey("licenses.id"), nullable=False),
            sa.Column("product_id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("expires_at", sa.Integer(), nullable=False),
            sa.Column("redemption_count", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("nonce"),
        )
    _ensure_index("ix_download_link_nonces_license_id", "download_link_nonces", ["license_id"])
    _ensure_index("ix_download_link_nonces_expires_at", "download_link_nonces", ["expires_at"])


def downgrade() -> None:
    if _has_table("download_link_nonces"):
        op.drop_table("download_link_nonces")
