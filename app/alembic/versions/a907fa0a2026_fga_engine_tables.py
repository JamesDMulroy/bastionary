"""Fine-grained authorization engine storage (merge plan W2).

fga_tuples gains time bounds (starts_at, expires_at) and per-tuple metadata,
a reverse (by-subject) index, a paging index and uniqueness (a constraint, plus
a partial unique index for direct tuples, whose NULL subject_relation never
collides). Duplicate rows are removed first, keeping the lowest id.
fga_models and fga_policies hold each namespace's authorization model and ABAC
policies as JSON. The three single-column indexes are dropped: ix_fga_lookup
covers them.

Downgrade is lossy by design: it deletes time-bounded tuples (the old schema
cannot express an expiry, and keeping them would make them permanent) and drops
fga_models and fga_policies.

Every step checks first, so the revision is safe on a database built by the
migration chain and on one built by create_all.

Revision ID: a907fa0a2026
Revises: f806a06a2026
Create Date: 2026-12-27 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "a907fa0a2026"
down_revision: Union[str, None] = "f806a06a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_NEW_COLUMNS = (
    ("starts_at", sa.DateTime()),
    ("expires_at", sa.DateTime()),
    ("metadata_json", sa.Text()),
)
_OLD_INDEXES = ("ix_fga_tuples_object_type", "ix_fga_tuples_object_id", "ix_fga_tuples_relation")
_UNIQUE_COLS = ["namespace", "object_type", "object_id", "relation",
                "subject_type", "subject_id", "subject_relation"]


def _create_tuples() -> None:
    op.create_table(
        "fga_tuples",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("namespace", sa.String(128), nullable=False, server_default="default"),
        sa.Column("object_type", sa.String(128), nullable=False),
        sa.Column("object_id", sa.String(256), nullable=False),
        sa.Column("relation", sa.String(128), nullable=False),
        sa.Column("subject_type", sa.String(128), nullable=False),
        sa.Column("subject_id", sa.String(256), nullable=False),
        sa.Column("subject_relation", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("created_by", sa.String(36), nullable=True),
        sa.Column("starts_at", sa.DateTime(), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("metadata_json", sa.Text(), nullable=True),
    )
    op.create_index("ix_fga_lookup", "fga_tuples",
                    ["namespace", "object_type", "object_id", "relation",
                     "subject_type", "subject_id"])


def upgrade() -> None:
    insp = inspect(op.get_bind())
    tables = set(insp.get_table_names())

    if "fga_tuples" not in tables:
        _create_tuples()
        insp = inspect(op.get_bind())
    else:
        have = {c["name"] for c in insp.get_columns("fga_tuples")}
        with op.batch_alter_table("fga_tuples") as batch:
            for name, typ in _NEW_COLUMNS:
                if name not in have:
                    batch.add_column(sa.Column(name, typ, nullable=True))

    indexes = {i["name"] for i in insp.get_indexes("fga_tuples")}
    for name in _OLD_INDEXES:
        if name in indexes:
            op.drop_index(name, table_name="fga_tuples")
    if "ix_fga_lookup" not in indexes:
        op.create_index("ix_fga_lookup", "fga_tuples",
                        ["namespace", "object_type", "object_id", "relation",
                         "subject_type", "subject_id"])
    if "ix_fga_tuple_subject" not in indexes:
        op.create_index("ix_fga_tuple_subject", "fga_tuples",
                        ["namespace", "subject_type", "subject_id", "relation"])
    if "ix_fga_tuple_page" not in indexes:
        op.create_index("ix_fga_tuple_page", "fga_tuples", ["namespace", "created_at", "id"])
    uniques = {u["name"] for u in insp.get_unique_constraints("fga_tuples")}
    if "uq_fga_tuple" not in uniques or "uq_fga_tuple_direct" not in indexes:
        # GROUP BY treats NULLs as equal, so this also folds duplicate direct tuples.
        op.execute(
            "DELETE FROM fga_tuples WHERE id NOT IN (SELECT MIN(id) FROM fga_tuples"
            f" GROUP BY {', '.join(_UNIQUE_COLS)})"
        )
    if "uq_fga_tuple" not in uniques:
        with op.batch_alter_table("fga_tuples") as batch:
            batch.create_unique_constraint("uq_fga_tuple", _UNIQUE_COLS)
    if "uq_fga_tuple_direct" not in indexes:
        op.create_index("uq_fga_tuple_direct", "fga_tuples", _UNIQUE_COLS[:-1], unique=True,
                        postgresql_where=sa.text("subject_relation IS NULL"),
                        sqlite_where=sa.text("subject_relation IS NULL"))

    if "fga_models" not in tables:
        op.create_table(
            "fga_models",
            sa.Column("namespace", sa.String(128), primary_key=True),
            sa.Column("model_json", sa.Text(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
        )
    if "fga_policies" not in tables:
        op.create_table(
            "fga_policies",
            sa.Column("id", sa.String(128), primary_key=True),
            sa.Column("namespace", sa.String(128), primary_key=True),
            sa.Column("policy_json", sa.Text(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    insp = inspect(op.get_bind())
    tables = set(insp.get_table_names())
    for name in ("fga_policies", "fga_models"):
        if name in tables:
            op.drop_table(name)
    if "fga_tuples" not in tables:
        return
    uniques = {u["name"] for u in insp.get_unique_constraints("fga_tuples")}
    indexes = {i["name"] for i in insp.get_indexes("fga_tuples")}
    have = {c["name"] for c in insp.get_columns("fga_tuples")}
    if {"starts_at", "expires_at"} <= have:
        op.execute("DELETE FROM fga_tuples WHERE starts_at IS NOT NULL OR expires_at IS NOT NULL")
    if "uq_fga_tuple_direct" in indexes:
        op.drop_index("uq_fga_tuple_direct", table_name="fga_tuples")
    with op.batch_alter_table("fga_tuples") as batch:
        if "uq_fga_tuple" in uniques:
            batch.drop_constraint("uq_fga_tuple", type_="unique")
        for name in ("ix_fga_tuple_subject", "ix_fga_tuple_page"):
            if name in indexes:
                batch.drop_index(name)
        for name, _typ in _NEW_COLUMNS:
            if name in have:
                batch.drop_column(name)
    for col, name in (("object_type", _OLD_INDEXES[0]), ("object_id", _OLD_INDEXES[1]),
                      ("relation", _OLD_INDEXES[2])):
        op.create_index(name, "fga_tuples", [col])
