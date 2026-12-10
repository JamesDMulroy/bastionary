"""HTTP denial, transaction and read-boundary contracts for security auditing."""
# covers: BAS-033
from datetime import datetime, timedelta, timezone
import inspect
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
import uuid

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from database import Base, get_db
from middleware.auth import get_current_user
from middleware.security_audit import SecurityAuditMiddleware
from middleware.security_headers import SecurityHeadersMiddleware
from models.security_audit import SecurityAuditEntry, SecurityAuditHead
from models.user import User, Session
from models.permission import Permission, Role, RolePermission, UserRole
from services import security_audit as audit
from services.security_audit import AuditPersistenceError
from utils.errors import AuthError


@pytest_asyncio.fixture
async def transaction_sessions(tmp_path):
    # covers: BAS-033
    engine = create_async_engine(
        'sqlite+aiosqlite:///' + str(tmp_path / 'security-integration.sqlite'),
        poolclass=NullPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync: Base.metadata.create_all(sync, tables=[
            User.__table__, Session.__table__,
            Permission.__table__, Role.__table__, RolePermission.__table__, UserRole.__table__,
            SecurityAuditEntry.__table__, SecurityAuditHead.__table__,
        ]))
    try:
        yield async_sessionmaker(engine, expire_on_commit=False)
    finally:
        await engine.dispose()


async def seed_user(maker):
    # covers: BAS-033
    uid, sid = str(uuid.uuid4()), str(uuid.uuid4())
    async with maker() as db:
        db.add(User(id=uid, email=uid+'@example.invalid', username=uid,
                    password_hash='synthetic-unused-hash', is_active=True))
        await db.flush()
        db.add(Session(id=sid, user_id=uid, refresh_token_hash='synthetic-unused-refresh-hash',
                       expires_at=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(hours=1),
                       revoked=False))
        await db.commit()
    return uid


@pytest.mark.asyncio
@pytest.mark.parametrize('status', [401, 403])
async def test_denial_is_committed_before_start_and_context_is_reset(monkeypatch, status):
    # covers: BAS-033
    from middleware import security_audit as middleware
    order=[]
    async def record(kind, **kwargs):
        assert kind == 'http.denied' and kwargs['http_status'] == status
        assert audit.current_security_scope.get()['state']['security_request_id']
        order.append('persist')
    monkeypatch.setattr(middleware, 'record_event', record)
    async def denied(scope, receive, send):
        await send({'type':'http.response.start', 'status':status,
                    'headers':[(b'content-type',b'application/json')]})
        await send({'type':'http.response.body', 'body':b'{"detail":"denied"}'})
    app=SecurityAuditMiddleware(denied)
    async def observing(scope, receive, send):
        async def observed(message):
            if message['type']=='http.response.start': order.append('start')
            await send(message)
        await app(scope, receive, observed)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=observing),base_url='http://synthetic') as client:
        response=await client.get('/protected')
    assert response.status_code==status and response.json()=={'detail':'denied'}
    assert order==['persist','start']
    uuid.UUID(response.headers['x-security-request-id'])
    assert audit.current_security_scope.get() is None


@pytest.mark.asyncio
async def test_audit_failure_replaces_denial_once_and_keeps_security_and_cors_headers(monkeypatch):
    # covers: BAS-033
    from middleware import security_audit as middleware
    monkeypatch.setattr(middleware,'record_event',AsyncMock(side_effect=AuditPersistenceError('synthetic unavailable')))
    async def denied(scope, receive, send):
        await send({'type':'http.response.start','status':401,'headers':[
            (b'content-type',b'application/json'),
            (b'access-control-allow-origin',b'https://synthetic.invalid'),
            (b'vary',b'Origin'),
        ]})
        await send({'type':'http.response.body','body':b'{"original":"must-not-escape"}', 'more_body':True})
        await send({'type':'http.response.body','body':b'also-suppressed'})
    app=SecurityHeadersMiddleware(SecurityAuditMiddleware(denied))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://synthetic') as client:
        response=await client.get('/protected')
    assert response.status_code==503
    assert response.json()=={'detail':'Security audit persistence unavailable'}
    assert response.headers['access-control-allow-origin']=='https://synthetic.invalid'
    assert response.headers['x-content-type-options']=='nosniff'
    assert 'strict-transport-security' in response.headers
    uuid.UUID(response.headers['x-security-request-id'])
    assert audit.current_security_scope.get() is None


@pytest.mark.asyncio
async def test_refresh_refusal_audit_survives_caller_rollback(transaction_sessions,monkeypatch):
    # covers: BAS-033
    from services import auth
    monkeypatch.setattr(audit,'async_session',transaction_sessions)
    monkeypatch.setattr(auth,'_refresh_impl',AsyncMock(side_effect=AuthError('synthetic refusal')))
    async with transaction_sessions() as caller:
        with pytest.raises(AuthError):
            await auth.refresh(caller,'synthetic-invalid-token')
        await caller.rollback()
    async with transaction_sessions() as db:
        rows=[row async for row in audit.iter_events(db)]
        assert len(rows)==1 and rows[0]['event_kind']=='token.refresh.refused'
        assert rows[0]['reason_code']=='AUTH_ERROR'
        assert (await audit.verify_events(db))['ok'] is True


@pytest.mark.asyncio
async def test_erasure_and_audit_commit_together(transaction_sessions):
    # covers: BAS-033
    from services import gdpr
    uid=await seed_user(transaction_sessions)
    async with transaction_sessions() as caller:
        assert (await gdpr.anonymize_user(caller,uid))['anonymized'] is True
    async with transaction_sessions() as db:
        user=(await db.execute(select(User).where(User.id==uid))).scalar_one()
        session=(await db.execute(select(Session).where(Session.user_id==uid))).scalar_one()
        rows=[row async for row in audit.iter_events(db,subject_user_id=uid)]
        assert user.is_active is False and session.revoked is True
        assert len(rows)==1 and rows[0]['event_kind']=='account.erased'
        assert rows[0]['before']=={'is_active':True,'unrevoked_sessions':1}
        assert rows[0]['after']=={'is_active':False,'unrevoked_sessions':0}
        assert (await audit.verify_events(db))['ok'] is True


@pytest.mark.asyncio
async def test_late_audit_failure_rolls_back_erasure_and_session_revocation(transaction_sessions,monkeypatch):
    # covers: BAS-033
    from services import gdpr
    uid=await seed_user(transaction_sessions)
    monkeypatch.setattr(audit,'record_event',AsyncMock(side_effect=AuditPersistenceError('synthetic late failure')))
    async with transaction_sessions() as caller:
        with pytest.raises(AuditPersistenceError):
            await gdpr.anonymize_user(caller,uid)
    async with transaction_sessions() as db:
        user=(await db.execute(select(User).where(User.id==uid))).scalar_one()
        session=(await db.execute(select(Session).where(Session.user_id==uid))).scalar_one()
        assert user.is_active is True and user.username==uid
        assert session.revoked is False
        assert [row async for row in audit.iter_events(db)]==[]
        assert (await audit.verify_events(db))['ok'] is True


@pytest.mark.asyncio
@pytest.mark.parametrize('owner,active,grant_scope,expected',[
    (True,True,'global',True),(True,True,'absent',False),
    (True,True,'tenant-role',False),(True,True,'tenant-assignment',False),
    (True,True,'app-permission',False),(False,True,'global',False),
    (True,False,'global',False),
])
async def test_real_audit_read_grant_requires_active_owner_and_explicit_global_scope(transaction_sessions,owner,active,grant_scope,expected):
    # covers: BAS-033
    from routers.audit import require_security_audit_reader
    uid=await seed_user(transaction_sessions)
    rid,pid=str(uuid.uuid4()),str(uuid.uuid4())
    async with transaction_sessions() as db:
        db.add(Permission(id=pid,code='admin.audit_log.read',category='system',
                          app_id=str(uuid.uuid4()) if grant_scope=='app-permission' else None))
        db.add(Role(id=rid,name='synthetic-audit-reader',
                    team_id=str(uuid.uuid4()) if grant_scope=='tenant-role' else None))
        await db.flush()
        db.add(RolePermission(role_id=rid,permission_id=pid))
        if grant_scope!='absent':
            db.add(UserRole(user_id=uid,role_id=rid,
                            team_id=str(uuid.uuid4()) if grant_scope=='tenant-assignment' else None))
        await db.commit()
    user=SimpleNamespace(id=uid,is_active=active,is_superadmin=owner)
    async with transaction_sessions() as db:
        if expected:
            assert await require_security_audit_reader(user=user,db=db) is user
        else:
            with pytest.raises(HTTPException) as error:
                await require_security_audit_reader(user=user,db=db)
            assert error.value.status_code==403


@pytest.mark.asyncio
@pytest.mark.parametrize('path',['/api/audit/security/events','/api/audit/security/verify'])
@pytest.mark.parametrize('actor,capability,status',[
    ('anonymous',True,401),('member',False,403),('member',True,403),
    ('disabled',True,403),('owner',False,403),('owner',True,200),
])
async def test_global_audit_read_requires_both_active_owner_and_read_capability(monkeypatch,path,actor,capability,status):
    # covers: BAS-033
    from routers import audit as router
    app=FastAPI()
    app.include_router(router.router,prefix='/api')
    async def current():
        if actor=='anonymous': return None
        return SimpleNamespace(id=str(uuid.uuid4()),is_superadmin=actor in ('owner','disabled'),is_active=actor!='disabled')
    async def read_capability():
        if not capability: raise HTTPException(403,'synthetic capability denial')
        return await current()
    async def database(): return object()
    app.dependency_overrides[get_current_user]=current
    app.dependency_overrides[get_db]=database
    for handler in [router.stream_security_events,router.verify_security_events]:
        dependency=inspect.signature(handler).parameters['_read_capability'].default.dependency
        app.dependency_overrides[dependency]=read_capability
    monkeypatch.setattr(audit,'record_event',AsyncMock())
    monkeypatch.setattr(audit,'verify_events',AsyncMock(return_value={'ok':True,'count':0}))
    async def rows(*args,**kwargs):
        yield {'event_kind':'synthetic.filtered.event'}
    monkeypatch.setattr(audit,'iter_events',rows)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://synthetic') as client:
        response=await client.get(path)
    assert response.status_code==status
    if status==200:
        audit.record_event.assert_awaited_once()
        if path.endswith('/events'):
            assert [json.loads(line) for line in response.text.splitlines()]==[{'event_kind':'synthetic.filtered.event'}]
    else:
        audit.record_event.assert_not_awaited()
