"""An administrator can disable a stolen or unwanted account, and enable it again.

USER.SET_ACTIVE needs user.manage. Disabling ends every session at once, so the
account's access tokens stop working; nobody can disable themselves, and only a
superadmin may change a superadmin's account. require_user then refuses the
disabled account, and enabling it restores sign-in.
"""
from datetime import UTC, datetime, timedelta

import commands.definitions  # noqa: F401 -- register the real command handlers
import models  # noqa: F401
import pytest
from commands.definitions import user_set_active
from commands.registry import registry
from database import Base
from fastapi import HTTPException
from middleware.auth import require_user
from models.user import Session, User
from services import user as user_svc
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from utils.errors import ForbiddenError


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


async def _user(db, name, superadmin=False):
    u = User(email=f"{name}@active.invalid", username=name,
             password_hash="synthetic-not-a-credential", is_active=True, is_superadmin=superadmin)
    db.add(u)
    await db.flush()
    db.add(Session(user_id=u.id, refresh_token_hash=f"synthetic-{name}",
                   expires_at=datetime.now(UTC).replace(tzinfo=None) + timedelta(days=1), revoked=False))
    await db.flush()
    return u


async def _live_sessions(db, user_id):
    rows = await db.execute(select(Session).where(Session.user_id == user_id, Session.revoked.is_(False)))
    return len(rows.scalars().all())


def test_command_needs_user_manage():
    cmd = registry.get("USER.SET_ACTIVE")
    assert cmd is not None
    assert cmd.auth_required
    assert cmd.permissions == ["user.manage"]


async def test_disable_ends_sessions_and_blocks_then_enable_restores(db):
    admin = await _user(db, "admin", superadmin=True)
    target = await _user(db, "target")
    assert await _live_sessions(db, target.id) == 1

    out = await user_svc.set_user_active(db, admin, target.id, False)
    assert out.is_active is False
    assert await _live_sessions(db, target.id) == 0
    assert await _live_sessions(db, admin.id) == 1
    with pytest.raises(HTTPException) as e:
        await require_user(target)
    assert e.value.status_code == 403

    out = await user_svc.set_user_active(db, admin, target.id, True)
    assert out.is_active is True
    assert await require_user(target) is target


async def test_command_answers_with_the_changed_user(db):
    admin = await _user(db, "admin", superadmin=True)
    target = await _user(db, "target")
    out = await user_set_active(db, admin, user_id=target.id, active=False)
    assert out["id"] == target.id and out["is_active"] is False
    assert out["updated_at"] is not None
    out = await user_set_active(db, admin, user_id=target.id, active=True)
    assert out["is_active"] is True


async def test_nobody_disables_themselves(db):
    admin = await _user(db, "admin", superadmin=True)
    with pytest.raises(ForbiddenError):
        await user_svc.set_user_active(db, admin, admin.id, False)
    assert admin.is_active is True
    assert await _live_sessions(db, admin.id) == 1


async def test_only_a_superadmin_changes_a_superadmin(db):
    root = await _user(db, "root", superadmin=True)
    manager = await _user(db, "manager")
    with pytest.raises(ForbiddenError):
        await user_svc.set_user_active(db, manager, root.id, False)
    assert root.is_active is True
    assert await _live_sessions(db, root.id) == 1
