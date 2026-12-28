"""Every table-defining module is registered, so a fresh install has every table."""

import contextlib
import importlib
import importlib.util
import pkgutil
from pathlib import Path

import pytest

sa = pytest.importorskip("sqlalchemy")
pytest.importorskip("alembic")

from alembic.migration import MigrationContext
from alembic.operations import Operations

_APP = Path(__file__).resolve().parents[2] / "app"
_MIGRATION = _APP / "alembic" / "versions" / "a915fa0a2026_create_missing_registered_tables.py"


def _import_everything():
    import authz_engine
    import services

    for pkg in (services, authz_engine):
        for info in pkgutil.walk_packages(pkg.__path__, pkg.__name__ + "."):
            # Optional extras may not import; the registry test still sees the rest.
            with contextlib.suppress(Exception):
                importlib.import_module(info.name)


def test_registry_covers_every_table_defined_anywhere():
    from database import Base, register_models

    registered = set(register_models().tables)
    _import_everything()
    unregistered = set(Base.metadata.tables) - registered
    assert not unregistered, (
        f"tables not registered in database.TABLE_MODULES: {sorted(unregistered)}"
    )


def test_registry_includes_the_tables_sign_in_needs():
    from database import register_models

    tables = set(register_models().tables)
    assert {"auth_hooks", "hook_secrets", "webauthn_credentials", "fga_tuples"} <= tables


def test_repair_migration_creates_missing_tables_and_is_idempotent():
    spec = importlib.util.spec_from_file_location("migration_a915", _MIGRATION)
    mig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig)
    assert mig.down_revision == "a914fa0a2026"

    from database import register_models

    metadata = register_models()
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        # A database bootstrapped before the fix: every table except auth_hooks.
        metadata.create_all(
            conn, tables=[t for t in metadata.sorted_tables if t.name != "auth_hooks"]
        )
        for _ in range(2):
            with Operations.context(MigrationContext.configure(conn)):
                mig.upgrade()
        assert set(metadata.tables) <= set(sa.inspect(conn).get_table_names())
