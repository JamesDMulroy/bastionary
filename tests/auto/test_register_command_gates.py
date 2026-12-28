"""AUTH.REGISTER through /api/v1/execute obeys the same gates as POST /auth/register.

An instance that turns public registration off, or requires a CAPTCHA, must not
accept a sign-up through the command API instead.
"""
import models.user  # noqa: F401
import pytest
from commands import definitions
from database import Base
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from utils.errors import BastionError

PARAMS = {"email": "new@example.com", "username": "newuser", "password": "CorrectHorseBatteryStaple!9"}


@pytest.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        yield session
    await engine.dispose()


class _Settings:
    def __init__(self, enabled):
        self.enable_public_registration = enabled


async def test_command_refuses_when_registration_disabled(db_session, monkeypatch):
    monkeypatch.setattr(definitions, "get_settings", lambda: _Settings(False))
    with pytest.raises(BastionError) as exc:
        await definitions.auth_register(db_session, None, **PARAMS)
    assert exc.value.code == "REGISTRATION_DISABLED"


async def test_command_refuses_missing_captcha(db_session, monkeypatch):
    monkeypatch.setattr(definitions, "get_settings", lambda: _Settings(True))
    monkeypatch.setattr(definitions, "is_captcha_enabled", lambda: True)

    async def fail(token, ip=None):
        return {"success": False, "error": "captcha_token_required"}

    monkeypatch.setattr(definitions, "verify_captcha", fail)
    with pytest.raises(BastionError) as exc:
        await definitions.auth_register(db_session, None, **PARAMS)
    assert exc.value.code == "CAPTCHA_FAILED"


async def test_command_passes_client_ip_to_captcha(db_session, monkeypatch):
    monkeypatch.setattr(definitions, "get_settings", lambda: _Settings(True))
    monkeypatch.setattr(definitions, "is_captcha_enabled", lambda: True)
    seen = {}

    async def ok(token, ip=None):
        seen.update(token=token, ip=ip)
        return {"success": True}

    monkeypatch.setattr(definitions, "verify_captcha", ok)
    await definitions.auth_register(db_session, None, captcha_token="t1", client_ip="203.0.113.7", **PARAMS)
    assert seen == {"token": "t1", "ip": "203.0.113.7"}


async def test_login_command_requires_captcha(db_session, monkeypatch):
    monkeypatch.setattr(definitions, "is_captcha_enabled", lambda: True)

    async def fail(token, ip=None):
        return {"success": False, "error": "captcha_token_required"}

    monkeypatch.setattr(definitions, "verify_captcha", fail)
    with pytest.raises(BastionError) as exc:
        await definitions.auth_login(db_session, None, email="a@example.com", password="x", client_ip="203.0.113.7")
    assert exc.value.code == "CAPTCHA_FAILED"


async def test_login_command_passes_client_ip(db_session, monkeypatch):
    monkeypatch.setattr(definitions, "is_captcha_enabled", lambda: False)
    seen = {}

    async def fake_login(db, **kw):
        seen.update(kw)
        return {"ok": True}

    monkeypatch.setattr(definitions.auth_svc, "login", fake_login)
    await definitions.auth_login(db_session, None, email="a@example.com", password="x", client_ip="203.0.113.7")
    assert seen["ip"] == "203.0.113.7"
    assert "client_ip" not in seen


def test_auth_commands_receive_client_ip():
    from commands.registry import registry

    assert registry.get("AUTH.REGISTER").inject_client_ip
    assert registry.get("AUTH.LOGIN").inject_client_ip


async def test_command_registers_when_open(db_session, monkeypatch):
    monkeypatch.setattr(definitions, "get_settings", lambda: _Settings(True))
    monkeypatch.setattr(definitions, "is_captcha_enabled", lambda: False)
    out = await definitions.auth_register(db_session, None, **PARAMS)
    assert out["email"] == PARAMS["email"]


def test_developer_page_names_only_real_commands():
    """Every command the developer page shows can actually be called."""
    import re
    from pathlib import Path

    from commands.registry import registry

    page = (Path(__file__).resolve().parents[2] / "app" / "hosted" / "developers.html").read_text(encoding="utf-8")
    shown = set(re.findall(r'cmd-name">([A-Z_]+\.[A-Z_.]+)<', page)) | set(re.findall(r'"command": "([A-Z_]+\.[A-Z_.]+)"', page))
    assert shown, "no commands found on the page"
    missing = sorted(c for c in shown if registry.get(c) is None)
    assert missing == []
