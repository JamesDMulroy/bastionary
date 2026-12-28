"""Trials (merge plan K3): one per user and app, extend, status, expiry."""
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import commands.trials  # noqa: F401 - registers the commands
import models  # noqa: F401 - registers every table
import pytest
from commands.registry import registry
from database import Base
from models.app import App
from models.license import License
from models.user import User
from pydantic import ValidationError as PydanticValidationError
from services import trials
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from utils.errors import NotFoundError, ValidationError


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        session.add(App(id="app1", name="App", slug="app"))
        for uid, sa in (("u1", False), ("u2", False), ("adm", True)):
            session.add(User(id=uid, username=uid, email=f"{uid}@example.test",
                             password_hash="x", is_superadmin=sa))
        await session.flush()
        yield session
    await engine.dispose()


def _user(uid, superadmin=False):
    return SimpleNamespace(id=uid, is_superadmin=superadmin)


async def _call(db, code, user, **params):
    cmd = registry.get(code)
    assert cmd is not None, code
    if cmd.params_model:
        params = cmd.params_model(**params).model_dump(exclude_none=True)
    return await cmd.handler(db, user, **params)


def test_commands_are_registered_with_the_right_gates():
    assert registry.get("TRIAL.CREATE").auth_required
    assert registry.get("TRIAL.STATUS").auth_required
    assert registry.get("TRIAL.EXTEND").permissions == ["license.manage"]
    with pytest.raises(PydanticValidationError):
        registry.get("TRIAL.CREATE").params_model(app_slug="app", days=0)
    with pytest.raises(PydanticValidationError):
        registry.get("TRIAL.EXTEND").params_model(license_id="x", days=366)


async def test_create_once_per_user_and_app(db):
    lic = await trials.create_trial(db, app_id="app1", user_id="u1", days=7)
    assert lic.is_trial and lic.status == "active" and lic.purchase_type == "trial"
    assert lic.trial_ends_at == lic.expires_at
    assert timedelta(days=6, hours=23) < lic.trial_ends_at - lic.trial_started_at <= timedelta(days=7)
    with pytest.raises(ValidationError):
        await trials.create_trial(db, app_id="app1", user_id="u1")
    other = await trials.create_trial(db, app_id="app1", user_id="u2")
    assert other.id != lic.id


async def test_status_before_and_after(db):
    assert await trials.check_trial_status(db, user_id="u1", app_id="app1") == {
        "has_trial": False, "eligible": True}
    lic = await trials.create_trial(db, app_id="app1", user_id="u1", days=14)
    st = await trials.check_trial_status(db, user_id="u1", app_id="app1")
    assert st["has_trial"] and not st["eligible"] and st["active"]
    assert st["license_id"] == lic.id and st["days_left"] in (13, 14)
    assert "key" not in st


async def test_extend_reactivates_and_counts(db):
    lic = await trials.create_trial(db, app_id="app1", user_id="u1", days=1)
    lic.trial_ends_at = lic.expires_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=1)
    await db.flush()
    assert await trials.expire_trials(db) == 1
    assert lic.status == "expired"
    out = await trials.extend_trial(db, license_id=lic.id, days=5)
    assert out.status == "active" and out.trial_extended_count == 1
    assert out.trial_ends_at > datetime.now(UTC).replace(tzinfo=None) + timedelta(days=4)
    assert out.expires_at == out.trial_ends_at


async def test_extend_refuses_non_trial(db):
    db.add(License(id="paid", user_id="u1", app_id="app1", key="K-PAID", key_hash="h"))
    await db.flush()
    with pytest.raises(NotFoundError):
        await trials.extend_trial(db, license_id="paid", days=5)
    with pytest.raises(NotFoundError):
        await trials.extend_trial(db, license_id="missing", days=5)


async def test_command_create_is_self_service_unless_admin(db):
    for chosen in ({"days": 3}, {"tier": "enterprise"}):
        with pytest.raises(ValidationError):
            await _call(db, "TRIAL.CREATE", _user("u1"), app_slug="app", **chosen)
    out = await _call(db, "TRIAL.CREATE", _user("u1"), app_slug="app")
    assert out["is_trial"] and out["user_id"] == "u1" and out["key"]
    with pytest.raises(NotFoundError):
        await _call(db, "TRIAL.CREATE", _user("u1"), app_slug="app", user_id="u2")
    out = await _call(db, "TRIAL.CREATE", _user("adm", True), app_slug="app", user_id="u2")
    assert out["user_id"] == "u2"
    st = await _call(db, "TRIAL.STATUS", _user("u2"), app_slug="app")
    assert st["has_trial"] and st["active"]
    ext = await _call(db, "TRIAL.EXTEND", _user("adm", True), license_id=out["id"], days=2)
    assert ext["trial_extended_count"] == 1


async def test_the_database_allows_one_trial_per_user_and_app(db):
    await trials.create_trial(db, app_id="app1", user_id="u1")
    # Simulate the race: a second request that passed the existence check.
    db.add(License(user_id="u1", app_id="app1", key="K-race", key_hash="h", is_trial=True))
    with pytest.raises(IntegrityError):
        await db.flush()
    await db.rollback()


async def test_create_reports_a_lost_race_as_already_having_a_trial(db, monkeypatch):
    await trials.create_trial(db, app_id="app1", user_id="u1")

    class NoRows:
        def scalar_one_or_none(self):
            return None

    real = db.execute

    async def blind_first_check(stmt, *a, **kw):
        blind_first_check.n += 1
        return NoRows() if blind_first_check.n == 1 else await real(stmt, *a, **kw)
    blind_first_check.n = 0
    monkeypatch.setattr(db, "execute", blind_first_check)
    with pytest.raises(ValidationError):
        await trials.create_trial(db, app_id="app1", user_id="u1")


async def test_extend_hides_another_tenants_trial(db):
    from tenancy import tenant_scope
    lic = await trials.create_trial(db, app_id="app1", user_id="u1")
    lic.tenant_id = "t1"
    await db.flush()
    with tenant_scope("t2"), pytest.raises(NotFoundError):
        await trials.extend_trial(db, license_id=lic.id, days=5)
    with tenant_scope("t1"):
        assert (await trials.extend_trial(db, license_id=lic.id, days=5)).trial_extended_count == 1
