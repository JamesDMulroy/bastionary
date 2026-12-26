"""Drop the product price fields and rename the license purchase columns.

Bastionary is free software and sells nothing, so products carry no price:

- products.price_cents, products.currency, products.purchase_type are dropped
- licenses.purchase_type becomes licenses.license_type; the old values
  "one_time" and "subscription" become "standard"
- licenses.purchased_at becomes licenses.issued_at

Every step checks first, so the revision is safe on a database built by the
migration chain and on one built by create_all.

Revision ID: f604a04a2026
Revises: f503a03a2026
Create Date: 2026-12-26 00:00:00.000000

The downgrade is lossy by design: the price columns return with their
defaults, and every 'standard' licence becomes 'one_time'.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "f604a04a2026"
down_revision: Union[str, None] = "f503a03a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(table: str) -> set[str]:
    insp = inspect(op.get_bind())
    if table not in insp.get_table_names():
        return set()
    return {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    product_cols = _columns("products")
    drop = [c for c in ("price_cents", "currency", "purchase_type") if c in product_cols]
    if drop:
        with op.batch_alter_table("products") as batch:
            for name in drop:
                batch.drop_column(name)

    license_cols = _columns("licenses")
    renames = [
        (old, new)
        for old, new in (("purchase_type", "license_type"), ("purchased_at", "issued_at"))
        if old in license_cols and new not in license_cols
    ]
    if renames:
        with op.batch_alter_table("licenses") as batch:
            for old, new in renames:
                batch.alter_column(old, new_column_name=new)

    if "license_type" in _columns("licenses"):
        op.execute(
            sa.text(
                "UPDATE licenses SET license_type = 'standard' "
                "WHERE license_type IN ('one_time', 'subscription')"
            )
        )


def downgrade() -> None:
    license_cols = _columns("licenses")
    renames = [
        (old, new)
        for old, new in (("license_type", "purchase_type"), ("issued_at", "purchased_at"))
        if old in license_cols and new not in license_cols
    ]
    if renames:
        with op.batch_alter_table("licenses") as batch:
            for old, new in renames:
                batch.alter_column(old, new_column_name=new)
    if "purchase_type" in _columns("licenses"):
        op.execute(
            sa.text(
                "UPDATE licenses SET purchase_type = 'one_time' "
                "WHERE purchase_type = 'standard'"
            )
        )

    product_cols = _columns("products")
    if product_cols:
        with op.batch_alter_table("products") as batch:
            if "price_cents" not in product_cols:
                batch.add_column(sa.Column("price_cents", sa.Integer(), server_default="0"))
            if "currency" not in product_cols:
                batch.add_column(sa.Column("currency", sa.String(3), server_default="usd"))
            if "purchase_type" not in product_cols:
                batch.add_column(sa.Column("purchase_type", sa.String(32), server_default="one_time"))
