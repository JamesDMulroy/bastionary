"""covers: BAS-032"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest


@pytest.mark.asyncio
async def test_anonymize_commits_before_success(monkeypatch):
    from services import gdpr

    user = SimpleNamespace(
        id="user-12345678", email="person@example.invalid", username="person",
        display_name="Person", avatar_url="avatar", password_hash="hash",
        mfa_secret="secret", mfa_enabled=True, oauth_provider="provider",
        oauth_id="oauth-id", is_active=True, email_verified=True,
    )
    result = SimpleNamespace(scalar_one_or_none=lambda: user, scalar_one=lambda: 1)
    db = SimpleNamespace(execute=AsyncMock(return_value=result), flush=AsyncMock(), commit=AsyncMock(), rollback=AsyncMock())
    from services import security_audit
    monkeypatch.setattr(security_audit, "record_event", AsyncMock())
    db.commit.side_effect = lambda: events.append("commit")
    events = []
    monkeypatch.setattr(gdpr.logger, "info", lambda *a, **kw: events.append("log"))

    value = await gdpr.anonymize_user(db, user.id)

    assert value == {"anonymized": True, "user_id": user.id}
    assert events == ["commit", "log"]
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_anonymize_commit_failure_propagates(monkeypatch):
    from services import gdpr

    user = SimpleNamespace(
        id="user-12345678", email="person@example.invalid", username="person",
        display_name="Person", avatar_url=None, password_hash="hash",
        mfa_secret=None, mfa_enabled=False, oauth_provider=None, oauth_id=None,
        is_active=True, email_verified=True,
    )
    result = SimpleNamespace(scalar_one_or_none=lambda: user, scalar_one=lambda: 1)
    db = SimpleNamespace(execute=AsyncMock(return_value=result), flush=AsyncMock(), commit=AsyncMock(side_effect=RuntimeError("commit failed")), rollback=AsyncMock())
    from services import security_audit
    monkeypatch.setattr(security_audit, "record_event", AsyncMock())
    log = Mock()
    monkeypatch.setattr(gdpr.logger, "info", log)

    with pytest.raises(RuntimeError, match="commit failed"):
        await gdpr.anonymize_user(db, user.id)
    log.assert_not_called()
    db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_anonymize_initial_user_select_locks_postgres_row(monkeypatch):
    from services import gdpr
    from sqlalchemy.dialects import postgresql

    user = SimpleNamespace(
        id="user-12345678", email="person@example.invalid", username="person",
        display_name="Person", avatar_url=None, password_hash="hash",
        mfa_secret=None, mfa_enabled=False, oauth_provider=None, oauth_id=None,
        is_active=True, email_verified=True,
    )
    statements = []

    async def execute(statement):
        statements.append(statement)
        if len(statements) == 1:
            return SimpleNamespace(scalar_one_or_none=lambda: user)
        return SimpleNamespace(scalar_one=lambda: 1)

    db = SimpleNamespace(execute=execute, flush=AsyncMock(), commit=AsyncMock(), rollback=AsyncMock())
    from services import security_audit
    monkeypatch.setattr(security_audit, "record_event", AsyncMock())
    await gdpr.anonymize_user(db, user.id)
    sql = str(statements[0].compile(dialect=postgresql.dialect())).upper()
    assert "FOR UPDATE" in sql


@pytest.mark.asyncio
@pytest.mark.parametrize("value,raises", [(True, False), (False, True), (None, True)])
async def test_lock_active_user_uses_fresh_scalar(value, raises):
    from services.session_guard import lock_active_user
    from utils.errors import AuthError

    result = SimpleNamespace(scalar_one_or_none=lambda: value)
    db = SimpleNamespace(execute=AsyncMock(return_value=result))
    if raises:
        with pytest.raises(AuthError, match="Account disabled"):
            await lock_active_user(db, "synthetic-user")
    else:
        await lock_active_user(db, "synthetic-user")
    db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_login_denies_stale_active_user_from_fresh_database_value(monkeypatch):
    from services import auth
    from utils.errors import AuthError

    user = SimpleNamespace(id="synthetic-user", is_active=True)
    result = SimpleNamespace(scalar_one_or_none=lambda: False)
    db = SimpleNamespace(execute=AsyncMock(return_value=result))
    mint = Mock()
    monkeypatch.setattr(auth, "create_access_token", mint)

    with pytest.raises(AuthError, match="Account disabled"):
        await auth.create_login_session(db, user)
    mint.assert_not_called()
