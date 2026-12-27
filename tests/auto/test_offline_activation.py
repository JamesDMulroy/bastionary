"""Offline activation (merge plan K4): machine-bound Ed25519 files with a grace period."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401 - registers every table
from database import Base
from models.app import App
from models.user import User
import commands.offline  # noqa: F401 - registers the commands
from commands.registry import registry
from services import jwt_keys, license_file
from services import license as license_svc
from services import offline_activation as offline
from tenancy import tenant_scope
from utils.errors import NotFoundError, ValidationError


@pytest.fixture(autouse=True)
def ed_key(tmp_path, monkeypatch):
    monkeypatch.setattr(jwt_keys, "_ED25519_KEY_PATH", tmp_path / "ed25519.pem")
    jwt_keys.get_ed25519_keys.cache_clear()
    yield
    jwt_keys.get_ed25519_keys.cache_clear()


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


async def _lic(db, max_activations=2, expires_at=None):
    return await license_svc.create_license(db, "app1", "u1", max_activations=max_activations,
                                            expires_at=expires_at)


def test_registration_gates():
    assert registry.get("LICENSE.ACTIVATE_OFFLINE").auth_required
    assert registry.get("LICENSE.DEACTIVATE_OFFLINE").auth_required
    assert not registry.get("LICENSE.VERIFY_OFFLINE").auth_required
    params = registry.get("LICENSE.ACTIVATE_OFFLINE").params_model
    with pytest.raises(ValueError):
        params(key="k", machine_fingerprint="m", grace_days=91)


async def test_activate_returns_machine_bound_file_and_uses_a_seat(db):
    lic = await _lic(db)
    out = await offline.activate_offline(db, key=lic.key, machine_fingerprint="m1",
                                         requester=_user("u1"), grace_days=5)
    content = out["license_file"]["content"]
    assert out["activation"]["activations_remaining"] == 1
    assert offline.verify_offline(content, "m1")["status"] == "active"
    assert offline.verify_offline(content, "m2")["status"] == "wrong_machine"
    assert offline.verify_offline(content)["payload"]["grace_days"] == 5
    assert offline.verify_offline(content[:-3] + "AAA")["status"] == "invalid"


async def test_default_grace_comes_from_settings(db):
    lic = await _lic(db)
    out = await offline.activate_offline(db, key=lic.key, machine_fingerprint="m1",
                                         requester=_user("u1"))
    assert out["license_file"]["grace_days"] == 7


async def test_other_user_and_unknown_key_look_the_same(db):
    lic = await _lic(db)
    for key, who in ((lic.key, "u2"), ("NOPE", "u1")):
        with pytest.raises(NotFoundError):
            await offline.activate_offline(db, key=key, machine_fingerprint="m1", requester=_user(who))
    await db.refresh(lic)
    assert lic.activation_count == 0
    out = await offline.activate_offline(db, key=lic.key, machine_fingerprint="m1",
                                         requester=_user("adm", True))
    assert out["license_file"]["machine"] == "m1"


async def test_other_tenant_key_is_not_found(db):
    lic = await _lic(db)
    lic.tenant_id = "seller-a"
    await db.flush()
    with tenant_scope("seller-b"):
        with pytest.raises(NotFoundError):
            await offline.activate_offline(db, key=lic.key, machine_fingerprint="m1", requester=_user("u1"))


async def test_seat_limit_and_deactivate_frees_it(db):
    lic = await _lic(db, max_activations=1)
    await offline.activate_offline(db, key=lic.key, machine_fingerprint="m1", requester=_user("u1"))
    with pytest.raises(ValidationError):
        await offline.activate_offline(db, key=lic.key, machine_fingerprint="m2", requester=_user("u1"))
    with pytest.raises(NotFoundError):
        await offline.deactivate_offline(db, key=lic.key, machine_fingerprint="m1", requester=_user("u2"))
    out = await offline.deactivate_offline(db, key=lic.key, machine_fingerprint="m1", requester=_user("u1"))
    assert out["deactivated"]
    await offline.activate_offline(db, key=lic.key, machine_fingerprint="m2", requester=_user("u1"))


def _file(expires_at, grace_days):
    return license_file.generate_license_file("K", "a@example.test", "app", expires_at=expires_at,
                                              machine="m1", grace_days=grace_days)


def test_grace_window_then_expired():
    now = datetime.now(timezone.utc)
    in_grace = offline.verify_offline(_file((now - timedelta(days=2)).isoformat(), 5), "m1")
    assert in_grace["valid"] and in_grace["status"] == "grace" and in_grace["payload"]["grace_until"]
    gone = offline.verify_offline(_file((now - timedelta(days=6)).isoformat(), 5), "m1")
    assert not gone["valid"] and gone["status"] == "expired"
    no_grace = offline.verify_offline(_file((now - timedelta(days=1)).isoformat(), 0), "m1")
    assert no_grace["status"] == "expired"


def test_grace_is_capped_in_the_signed_file():
    payload = license_file.verify_license_file(_file("2999-01-01T00:00:00", 10_000))[1]
    assert payload["grace_days"] == license_file.MAX_GRACE_DAYS


def test_plain_file_still_verifies_unchanged():
    content = license_file.generate_license_file("K", "a@example.test", "app")
    ok, payload = license_file.verify_license_file(content, machine="any")
    assert ok and "machine" not in payload and "grace_days" not in payload


async def test_verify_command_is_public(db):
    content = _file("2999-01-01T00:00:00", 0)
    out = await registry.get("LICENSE.VERIFY_OFFLINE").handler(db, None, content=content,
                                                               machine_fingerprint="m1")
    assert out["status"] == "active"
