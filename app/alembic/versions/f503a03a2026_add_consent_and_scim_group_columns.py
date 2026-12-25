"""Add the consent and SCIM group columns the models expect.

The models gained four columns that no earlier revision created, so a
database built by the migration chain lacked them:

- oauth_consent_grants.remembered, oauth_consent_grants.updated_at
- scim_groups.org_id, scim_groups.connection_id

A database built by create_all already has them, so every step checks first
and the revision is safe to run on either kind.

Revision ID: f503a03a2026
Revises: f402a02a2026
Create Date: 2026-12-25 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "f503a03a2026"
down_revision: Union[str, None] = "f402a02a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_SCIM_LINKS = (
    ("org_id", "organizations", "ix_scim_groups_org_id", "fk_scim_groups_org_id"),
    ("connection_id", "enterprise_connections", "ix_scim_groups_connection_id", "fk_scim_groups_connection_id"),
)


def _has_table(name: str) -> bool:
    return name in inspect(op.get_bind()).get_table_names()


def _columns(table: str) -> set[str]:
    return {c["name"] for c in inspect(op.get_bind()).get_columns(table)}


def _indexes(table: str) -> set[str]:
    return {ix["name"] for ix in inspect(op.get_bind()).get_indexes(table)}


def upgrade() -> None:
    if _has_table("oauth_consent_grants"):
        have = _columns("oauth_consent_grants")
        if not {"remembered", "updated_at"} <= have:
            # SQLite cannot add a column whose default is not a constant, so
            # the table is rebuilt there; other databases use a plain ALTER.
            recreate = "always" if op.get_bind().dialect.name == "sqlite" else "auto"
            with op.batch_alter_table("oauth_consent_grants", recreate=recreate) as batch:
                if "remembered" not in have:
                    batch.add_column(sa.Column("remembered", sa.Boolean(), nullable=False, server_default=sa.true()))
                if "updated_at" not in have:
                    batch.add_column(sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()))

    if _has_table("scim_groups"):
        have = _columns("scim_groups")
        missing = [link for link in _SCIM_LINKS if link[0] not in have]
        if missing:
            with op.batch_alter_table("scim_groups") as batch:
                for column, target, _index, fk in missing:
                    batch.add_column(sa.Column(column, sa.String(36), nullable=True))
                    batch.create_foreign_key(fk, target, [column], ["id"], ondelete="CASCADE")
        present = _indexes("scim_groups")
        for column, _target, index, _fk in _SCIM_LINKS:
            if index not in present:
                op.create_index(index, "scim_groups", [column])


def downgrade() -> None:
    if _has_table("scim_groups"):
        present = _indexes("scim_groups")
        have = _columns("scim_groups")
        for column, _target, index, _fk in _SCIM_LINKS:
            if index in present:
                op.drop_index(index, table_name="scim_groups")
        doomed = [link for link in _SCIM_LINKS if link[0] in have]
        if doomed:
            with op.batch_alter_table("scim_groups") as batch:
                for column, _target, _index, _fk in doomed:
                    batch.drop_column(column)

    if _has_table("oauth_consent_grants"):
        have = _columns("oauth_consent_grants")
        with op.batch_alter_table("oauth_consent_grants") as batch:
            for column in ("remembered", "updated_at"):
                if column in have:
                    batch.drop_column(column)
