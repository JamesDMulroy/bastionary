"""The model-history migration builds what the model declares, twice safely, and reverses."""
import importlib.util
from pathlib import Path

import pytest

sa = pytest.importorskip("sqlalchemy")
pytest.importorskip("alembic")

from alembic.migration import MigrationContext  # noqa: E402
from alembic.operations import Operations  # noqa: E402

_MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "app" / "alembic" / "versions" / "a908fa0a2026_fga_model_versions.py"
)


def _load():
    spec = importlib.util.spec_from_file_location("migration_a908", _MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn, fn):
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def _shape(conn):
    insp = sa.inspect(conn)
    if "fga_model_versions" not in insp.get_table_names():
        return None
    return (
        {(c["name"], c["nullable"]) for c in insp.get_columns("fga_model_versions")},
        {(i["name"], tuple(i["column_names"])) for i in insp.get_indexes("fga_model_versions")},
    )


def test_upgrade_twice_matches_model_then_downgrade(tmp_path):
    from authz_engine.persistence import ModelVersion

    mig = _load()
    migrated = sa.create_engine(f"sqlite:///{tmp_path / 'm.db'}")
    declared = sa.create_engine(f"sqlite:///{tmp_path / 'd.db'}")
    with migrated.begin() as conn:
        _run(conn, mig.upgrade)
        _run(conn, mig.upgrade)
        got = _shape(conn)
    with declared.begin() as conn:
        ModelVersion.__table__.create(conn)
        want = _shape(conn)
    assert got == want
    with migrated.begin() as conn:
        _run(conn, mig.downgrade)
        assert _shape(conn) is None
    assert mig.down_revision == "a907fa0a2026"
