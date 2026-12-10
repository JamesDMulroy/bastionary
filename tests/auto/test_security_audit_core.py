"""Core persistence contracts for the security audit chain."""
# covers: BAS-033
import asyncio
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import delete, select, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from database import Base
from models.security_audit import SecurityAuditEntry, SecurityAuditHead
from services.security_audit import AuditPersistenceError, iter_events, record_event, verify_events


@pytest_asyncio.fixture
async def audit_sessions(tmp_path):
    # Independent real connections, rather than one in-memory StaticPool handle.
    # covers: BAS-033
    engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "audit.sqlite"), poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync: Base.metadata.create_all(sync, tables=[SecurityAuditEntry.__table__, SecurityAuditHead.__table__]))
    maker = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield maker
    finally:
        await engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize('mutation', ['update', 'delete'])
async def test_append_verify_and_immutable(audit_sessions, mutation):
    # covers: BAS-033
    async with audit_sessions() as db:
        first = await record_event("test.created", db=db, after={"enabled": True})
        await db.commit()
        assert (await verify_events(db))["ok"] is True
        statement = (update(SecurityAuditEntry).values(event_kind="tampered")
                     if mutation == 'update' else delete(SecurityAuditEntry))
        with pytest.raises(DBAPIError, match='immutable'):
            async with db.begin_nested():
                await db.execute(statement.where(SecurityAuditEntry.id == first.id))
        await db.rollback()
        rows = [item async for item in iter_events(db)]
        assert len(rows) == 1
        assert rows[0]["event_kind"] == "test.created"


@pytest.mark.asyncio
async def test_concurrent_appends_form_one_chain(audit_sessions):
    # covers: BAS-033
    async def append(kind):
        # covers: BAS-033
        async with audit_sessions() as db:
            await record_event(kind, db=db)
            await db.commit()
    await asyncio.gather(append("test.one"), append("test.two"))
    async with audit_sessions() as db:
        result = await verify_events(db)
        assert result["ok"] is True
        assert result["count"] == 2


@pytest.mark.asyncio
async def test_head_mismatch_fails_without_reinitializing(audit_sessions):
    # covers: BAS-033
    async with audit_sessions() as db:
        await record_event("test.created", db=db)
        await db.commit()
        await db.execute(update(SecurityAuditHead).values(last_hash="wrong"))
        await db.commit()
        with pytest.raises(AuditPersistenceError):
            await record_event("test.next", db=db)


@pytest.mark.asyncio
async def test_independent_record_event_commits(audit_sessions, monkeypatch):
    # covers: BAS-033
    from services import security_audit
    monkeypatch.setattr(security_audit, "async_session", audit_sessions)
    await record_event("test.durable", after={"value": "known"})
    async with audit_sessions() as db:
        result = await verify_events(db)
        assert result["ok"] is True and result["count"] == 1


@pytest.mark.asyncio
async def test_caller_rollback_discards_entry_and_head_advance(audit_sessions):
    # covers: BAS-033
    async with audit_sessions() as db:
        await record_event("test.rolled_back", db=db)
        await db.rollback()
    async with audit_sessions() as db:
        result = await verify_events(db)
        head = (await db.execute(select(SecurityAuditHead))).scalar_one()
        assert result["ok"] is True and result["count"] == 0
        assert head.last_id is None and head.last_hash == "GENESIS"


@pytest.mark.asyncio
async def test_empty_chain_is_valid(audit_sessions):
    # covers: BAS-033
    async with audit_sessions() as db:
        result = await verify_events(db)
        assert result['ok'] is True and result['count'] == 0
        assert result['head_consistent'] is True


@pytest.mark.asyncio
async def test_missing_head_does_not_hide_entries_or_reset_history(audit_sessions):
    # covers: BAS-033
    async with audit_sessions() as db:
        await record_event('test.created', db=db)
        await db.commit()
        await db.execute(delete(SecurityAuditHead))
        await db.commit()
        with pytest.raises(AuditPersistenceError):
            await record_event('test.must-not-persist', db=db)
        await db.rollback()
        result = await verify_events(db)
        assert result['ok'] is False and result['count'] == 1
        assert result['head_consistent'] is False
        assert (await db.execute(select(SecurityAuditHead))).scalar_one_or_none() is None
        assert len([row async for row in iter_events(db)]) == 1


@pytest.mark.asyncio
async def test_cached_head_observes_another_connection_append(audit_sessions):
    # covers: BAS-033
    async with audit_sessions() as cached:
        head = (await cached.execute(select(SecurityAuditHead))).scalar_one()
        await cached.commit()
        async with audit_sessions() as other:
            await record_event('test.other', db=other)
            await other.commit()
        assert head.last_id is None
        await record_event('test.cached', db=cached)
        await cached.commit()
        result = await verify_events(cached)
        assert result['ok'] is True and result['count'] == 2


@pytest.mark.asyncio
async def test_verifier_detects_corruption_and_checks_remaining_rows(audit_sessions):
    # covers: BAS-033
    async with audit_sessions() as db:
        first = await record_event('test.first', db=db)
        second = await record_event('test.second', db=db)
        await db.commit()
        db.expunge(first)
        db.expunge(second)
    # Simulate corrupted loaded storage; no trigger or persisted row is changed.
    first.reason_code = 'corrupted-loaded-value'
    async def snapshot():
        # covers: BAS-033
        yield first, 1, second.id, second.integrity_hash
        yield second, 1, second.id, second.integrity_hash
    fake = SimpleNamespace(stream=AsyncMock(return_value=snapshot()))
    result = await verify_events(fake)
    assert result['ok'] is False and result['count'] == 2
    assert result['first_broken_id'] == first.id
    async with audit_sessions() as db:
        assert (await verify_events(db))['ok'] is True


@pytest.mark.asyncio
async def test_metadata_omits_credentials_raw_path_query_and_plaintext_agent(audit_sessions):
    # covers: BAS-033
    from services import security_audit as audit
    sentinel = 'SYNTHETIC_CREDENTIAL_DO_NOT_RECORD'
    agent = 'SYNTHETIC_PRIVATE_USER_AGENT'
    request_id = str(uuid.uuid4())
    scope = {
        'type': 'http', 'http_version': '1.1', 'method': 'POST', 'scheme': 'http',
        'path': '/' + sentinel, 'query_string': ('token=' + sentinel).encode(),
        'headers': [(b'authorization', ('Bearer ' + sentinel).encode()),
                    (b'user-agent', agent.encode())],
        'client': ('127.0.0.1', 12345), 'server': ('synthetic', 80),
        'state': {'security_request_id': request_id},
        'route': SimpleNamespace(path='/api/auth/refresh'),
        '_synthetic_body': {'password': sentinel},
    }
    before = {'enabled': True}
    token = audit.current_security_scope.set(scope)
    try:
        async with audit_sessions() as db:
            entry = await record_event('token.refresh.refused', db=db, before=before)
            before['enabled'] = False
            await db.commit()
            row = audit.event_to_dict(entry)
            serialized = json.dumps(row)
            assert sentinel not in serialized and agent not in serialized
            assert row['user_agent'] == 'sha256:' + hashlib.sha256(agent.encode()).hexdigest()
            assert row['source_ip'] == '127.0.0.1'
            assert row['request_id'] == request_id
            assert row['route_template'] == '/api/auth/refresh'
            assert row['before'] == {'enabled': True}
            assert row['event_time_utc'].endswith('Z')
    finally:
        audit.current_security_scope.reset(token)
