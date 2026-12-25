"""The consent and SCIM column migration must run on SQLite as well as Postgres.

SQLite refuses a plain ADD COLUMN whose default is not a constant, so the
migration rebuilds the table there. This runs it against an old-shape SQLite
database that already holds a row.
"""
import importlib.util
from pathlib import Path

import pytest

sa = pytest.importorskip("sqlalchemy")
pytest.importorskip("alembic")

from alembic.migration import MigrationContext  # noqa: E402
from alembic.operations import Operations  # noqa: E402

_MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "app" / "alembic" / "versions"
    / "f503a03a2026_add_consent_and_scim_group_columns.py"
)

_OLD_SCHEMA = (
    "create table organizations (id varchar(36) primary key)",
    "create table enterprise_connections (id varchar(36) primary key)",
    "create table oauth_consent_grants (id varchar(36) primary key, user_id varchar(36) not null)",
    "create table scim_groups (id varchar(36) primary key, display_name varchar(255))",
    "insert into oauth_consent_grants (id, user_id) values ('g1', 'u1')",
    "insert into scim_groups (id, display_name) values ('s1', 'Staff')",
)


def _load():
    spec = importlib.util.spec_from_file_location("migration_f503", _MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _columns(conn, table):
    return {c["name"] for c in sa.inspect(conn).get_columns(table)}


def test_upgrade_and_downgrade_on_sqlite(tmp_path):
    migration = _load()
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    try:
        with engine.begin() as conn:
            for statement in _OLD_SCHEMA:
                conn.execute(sa.text(statement))

            with Operations.context(MigrationContext.configure(conn)):
                migration.upgrade()
                migration.upgrade()  # a second run changes nothing

            assert {"remembered", "updated_at"} <= _columns(conn, "oauth_consent_grants")
            assert {"org_id", "connection_id"} <= _columns(conn, "scim_groups")
            row = conn.execute(
                sa.text("select user_id, remembered, updated_at from oauth_consent_grants where id = 'g1'")
            ).one()
            assert row.user_id == "u1"
            assert row.remembered in (1, True)
            assert row.updated_at is not None
            assert conn.execute(sa.text("select count(*) from scim_groups")).scalar() == 1

            with Operations.context(MigrationContext.configure(conn)):
                migration.downgrade()

            assert not {"remembered", "updated_at"} & _columns(conn, "oauth_consent_grants")
            assert not {"org_id", "connection_id"} & _columns(conn, "scim_groups")
            assert conn.execute(sa.text("select count(*) from oauth_consent_grants")).scalar() == 1
    finally:
        engine.dispose()
