"""A fresh install sets itself up on first start, and never with a public password."""
import models  # noqa: F401  (registers every table)
import pytest
import seed
from database import Base
from models.permission import Role
from models.user import User
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


@pytest.fixture
async def empty_db(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{(tmp_path / 'fresh.db').as_posix()}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def no_init():
        return None

    monkeypatch.setattr(seed, "async_session", sessions)
    monkeypatch.setattr(seed, "init_db", no_init)
    yield sessions
    await engine.dispose()


def _settings(monkeypatch, password):
    real = seed.get_settings()
    fake = real.model_copy(update={"superadmin_password": password})
    monkeypatch.setattr(seed, "get_settings", lambda: fake)
    return fake


async def _count(sessions, model):
    async with sessions() as s:
        return (await s.execute(select(func.count()).select_from(model))).scalar_one()


async def test_first_start_creates_roles_and_the_administrator(empty_db, monkeypatch):
    cfg = _settings(monkeypatch, "a-password-the-operator-chose-1")

    stats = await seed.first_run_setup()

    assert stats["superadmin_created"] is True
    assert await _count(empty_db, Role) > 0
    async with empty_db() as s:
        admin = (await s.execute(select(User))).scalar_one()
    assert admin.email == cfg.superadmin_email
    assert admin.is_superadmin is True
    assert admin.password_hash != "a-password-the-operator-chose-1"


async def test_second_start_changes_nothing(empty_db, monkeypatch):
    _settings(monkeypatch, "a-password-the-operator-chose-1")
    await seed.first_run_setup()

    assert await seed.first_run_setup() is None
    assert await _count(empty_db, User) == 1


async def test_placeholder_password_never_becomes_an_administrator(empty_db, monkeypatch):
    _settings(monkeypatch, seed.PLACEHOLDER_PASSWORD)

    stats = await seed.first_run_setup()

    assert stats["superadmin_skipped"] == "password"
    assert await _count(empty_db, User) == 0
    assert await _count(empty_db, Role) > 0


@pytest.mark.parametrize("password", ["", "   ", " " * 20, "short-pass"])
async def test_empty_or_short_password_never_becomes_an_administrator(empty_db, monkeypatch, password):
    _settings(monkeypatch, password)

    stats = await seed.first_run_setup()

    assert stats["superadmin_skipped"] == "password"
    assert await _count(empty_db, User) == 0


@pytest.mark.parametrize("email", ["admin@site.test", "admin@localhost", "not-an-address", ""])
async def test_an_address_sign_in_refuses_never_becomes_an_administrator(empty_db, monkeypatch, email):
    real = seed.get_settings()
    fake = real.model_copy(update={"superadmin_password": "a-password-the-operator-chose-1", "superadmin_email": email})
    monkeypatch.setattr(seed, "get_settings", lambda: fake)

    stats = await seed.first_run_setup()

    assert stats["superadmin_skipped"] == "email"
    assert await _count(empty_db, User) == 0


def test_the_admin_address_check_matches_sign_in():
    from schemas.auth import LoginParams

    for email in ("admin@example.com", "ops@company.io", "admin@site.test", "admin@localhost"):
        try:
            LoginParams(email=email, password="x")
            accepted = True
        except Exception:
            accepted = False
        assert seed.usable_admin_email(email) is accepted, email


def test_production_refuses_an_empty_administrator_password():
    import config

    settings = config.Settings(debug=False, jwt_secret="j" * 40, superadmin_password="")

    with pytest.raises(SystemExit):
        config._validate_production_settings(settings)


async def test_a_failure_does_not_stop_the_server(empty_db, monkeypatch):
    async def boom(db=None):
        raise RuntimeError("database went away")

    monkeypatch.setattr(seed, "seed_data", boom)

    assert await seed.first_run_setup() is None
