"""Add launch_offer_claims and feedback (optional sales module, in-app feedback).

Each table is created only when missing, so the revision is safe on a database
built by the migration chain and on one built by create_all.

Revision ID: f705a05a2026
Revises: f604a04a2026
Create Date: 2026-12-26 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "f705a05a2026"
down_revision: Union[str, None] = "f604a04a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    tables = set(inspect(op.get_bind()).get_table_names())
    if "launch_offer_claims" not in tables:
        op.create_table(
            "launch_offer_claims",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("product_slug", sa.String(128), nullable=False),
            sa.Column("email", sa.String(320), nullable=False),
            sa.Column("seq", sa.Integer(), nullable=False),
            sa.Column("license_id", sa.String(36), nullable=True),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint("product_slug", "seq", name="uq_launch_offer_product_seq"),
            sa.UniqueConstraint("product_slug", "email", name="uq_launch_offer_product_email"),
        )
        op.create_index("ix_launch_offer_claims_license_id", "launch_offer_claims", ["license_id"])
    if "feedback" not in tables:
        op.create_table(
            "feedback",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("product_slug", sa.String(128), nullable=False),
            sa.Column("kind", sa.String(16), nullable=False),
            sa.Column("rating", sa.Integer(), nullable=True),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("app_version", sa.String(64), nullable=True),
            sa.Column("license_id", sa.String(36), nullable=True),
            sa.Column("key_hash", sa.String(64), nullable=True),
            sa.Column("contact_email", sa.String(320), nullable=True),
            sa.Column("ip_hash", sa.String(64), nullable=True),
            sa.Column("status", sa.String(16), nullable=False, server_default="new"),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        )
        op.create_index("ix_feedback_license_id", "feedback", ["license_id"])
        op.create_index("ix_feedback_product_created", "feedback", ["product_slug", "created_at"])


def downgrade() -> None:
    tables = set(inspect(op.get_bind()).get_table_names())
    if "feedback" in tables:
        op.drop_table("feedback")
    if "launch_offer_claims" in tables:
        op.drop_table("launch_offer_claims")
