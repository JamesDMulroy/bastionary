from pathlib import Path

_ENV = Path(__file__).resolve().parents[2] / "app" / "alembic" / "env.py"


def test_env_file_exists():
    assert _ENV.is_file()


def test_env_defines_migration_callables():
    src = _ENV.read_text(encoding="utf-8")
    for name in ("run_migrations_offline", "do_run_migrations",
                 "run_async_migrations", "run_migrations_online"):
        assert ("def " + name) in src, name
