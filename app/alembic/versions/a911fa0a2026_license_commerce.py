"""Licence commerce columns (merge plan K1).

Adds what the licence engine needs to sell and track a licence: the tenant it
belongs to, how it was bought (one_time or subscription), the payment provider
and that provider's customer, subscription and payment ids, an optional limit
on concurrent sessions and when the last payment failed. Every column is
nullable, so existing licences are untouched; purchase_type defaults to
one_time. Each step checks first, so the revision is safe to run twice and on
a database built by create_all.

Revision ID: a911fa0a2026
Revises: a910fa0a2026
Create Date: 2026-12-27 23:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "a911fa0a2026"
down_revision: Union[str, None] = "a910fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLE = "licenses"


def _columns():
    return (
        (sa.Column("tenant_id", sa.String(64), nullable=True), True),
        (sa.Column("purchase_type", sa.String(32), nullable=True, server_default="one_time"), False),
        (sa.Column("payment_provider", sa.String(32), nullable=True), True),
        (sa.Column("provider_customer_id", sa.String(255), nullable=True), True),
        (sa.Column("provider_subscription_id", sa.String(255), nullable=True), True),
        (sa.Column("provider_payment_id", sa.String(255), nullable=True), True),
        (sa.Column("concurrent_limit", sa.Integer(), nullable=True), False),
        (sa.Column("last_payment_failed_at", sa.DateTime(), nullable=True), False),
    )


def upgrade() -> None:
    insp = inspect(op.get_bind())
    have = {c["name"] for c in insp.get_columns(_TABLE)}
    for column, _ in _columns():
        if column.name not in have:
            op.add_column(_TABLE, column)
    existing = {i["name"] for i in inspect(op.get_bind()).get_indexes(_TABLE)}
    for column, indexed in _columns():
        name = f"ix_{_TABLE}_{column.name}"
        if indexed and name not in existing:
            op.create_index(name, _TABLE, [column.name])


def downgrade() -> None:
    insp = inspect(op.get_bind())
    existing = {i["name"] for i in insp.get_indexes(_TABLE)}
    have = {c["name"] for c in insp.get_columns(_TABLE)}
    for column, indexed in _columns():
        name = f"ix_{_TABLE}_{column.name}"
        if indexed and name in existing:
            op.drop_index(name, table_name=_TABLE)
    with op.batch_alter_table(_TABLE) as batch:
        for column, _ in _columns():
            if column.name in have:
                batch.drop_column(column.name)
