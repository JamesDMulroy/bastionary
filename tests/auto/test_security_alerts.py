"""CA-01 durable security alert behavior against an isolated TEST PostgreSQL schema."""
# covers: BAS-037
from __future__ import annotations

import asyncio
import base64
import hashlib
import inspect
import json
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from database import Base
from models.mail_delivery import MailDeliveryAttempt, MailDeliveryJob
from models.email_otp import EmailOTPCode
from models.device_auth import DeviceAuthGrant
from models.oidc import OIDCClient, OIDCAuthorizationCode, OIDCRefreshToken
from models.security_alert import SecurityAlertCursor, SecurityAlertGroup
from models.security_audit import SecurityAuditEntry
from models.user import Session, User
from services.mail_delivery import DeliveryOutcome, PreparedDelivery, process_one, utc_text
from services.security_alerts import enqueue_privileged_signin, enqueue_privileged_stateless_signin, process_denial_event


@pytest_asyncio.fixture
# covers: BAS-037
async def alert_db(monkeypatch):
    # covers: BAS-037
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("requires PostgreSQL: TEST_DATABASE_URL (postgresql+asyncpg) is not set")
    if not url.startswith("postgresql+asyncpg://"):
        pytest.fail("TEST_DATABASE_URL must use postgresql+asyncpg")
    control = create_async_engine(url)
    schema = "ca01_" + uuid.uuid4().hex
    async with control.connect() as connection:
        identity = (await connection.execute(text("SELECT current_database(), current_user"))).one()
        assert identity == ("bastionary_test", "bastionary-test")
    async with control.begin() as connection:
        await connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema}})
    try:
        async with engine.begin() as connection:
            tables = [
                User.__table__, Session.__table__, MailDeliveryJob.__table__, MailDeliveryAttempt.__table__,
                EmailOTPCode.__table__, DeviceAuthGrant.__table__, OIDCClient.__table__,
                OIDCAuthorizationCode.__table__, OIDCRefreshToken.__table__,
                SecurityAuditEntry.__table__, SecurityAlertCursor.__table__, SecurityAlertGroup.__table__,
            ]
            # The live root uses a DB JTI guard; retained app/ uses its older cache.
            # Sign-in paths also read hook, flow, risk, claim and identity-provider
            # tables. Load the sign-in services, then add every table they register.
            import importlib
            for module in ("services.custom_claims", "services.auth", "services.magic_link",
                           "services.email_otp", "services.flow_runner", "services.auth_hooks",
                           "services.risk_engine", "services.anomaly_detection",
                           "services.impossible_travel", "models.domain_idp"):
                importlib.import_module(module)
            listed = {table.name for table in tables}
            tables.extend(t for t in Base.metadata.sorted_tables if t.name not in listed)
            await connection.run_sync(lambda sync: Base.metadata.create_all(sync, tables=tables))
        maker = async_sessionmaker(engine, expire_on_commit=False)
        # Out-of-band writers (failed-attempt counters) open their own session:
        # point them at this test schema, not the default application database.
        import database
        monkeypatch.setattr(database, "async_session", maker)
        yield maker
    finally:
        await engine.dispose()
        async with control.begin() as connection:
            await connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        await control.dispose()


def _new_event(kind: str, request_id: str, at: datetime, source_ip: str | None,
               reason: str | None = None) -> SecurityAuditEntry:
    # covers: BAS-037
    return SecurityAuditEntry(event_id=str(uuid.uuid4()), request_id=request_id, event_kind=kind,
        event_time_utc=utc_text(at), actor_user_id=None, subject_user_id=None, scope_id="bastionary-auth",
        capability=None, before_state=None, after_state=None, reason_code=reason, source_ip=source_ip,
        user_agent=None, http_method="GET", route_template="/synthetic", http_status=401,
        prev_hash="synthetic", integrity_hash="synthetic")


async def _add_events(factory, events: list[SecurityAuditEntry]) -> list[int]:
    # covers: BAS-037
    async with factory() as db:
        db.add_all(events)
        await db.flush()
        ids = [row.id for row in events]
        await db.commit()
        return ids


@pytest.mark.asyncio
# covers: BAS-037
async def test_create_all_seeds_the_alert_cursor(alert_db):
    # covers: BAS-037
    """A fresh install is built by create_all, not by the seeding migration."""
    async with alert_db() as db:
        cursor = await db.get(SecurityAlertCursor, 1)
        assert cursor is not None and cursor.start_event_id == 0 and cursor.last_event_id == 0
        assert await process_denial_event(alert_db) is False


@pytest.mark.asyncio
async def test_privileged_signin_requires_fresh_active_platform_superadmin_and_session(alert_db, monkeypatch):
    # covers: BAS-037
    from config import get_settings
    settings = get_settings()
    monkeypatch.setattr(settings, "email_provider", "resend")
    monkeypatch.setattr("config.get_settings", lambda: settings)
    owner_id, member_id, inactive_id = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    owner_session, member_session, inactive_session = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    async with alert_db() as db:
        db.add_all([
            User(id=owner_id, email="owner@example.invalid", username="owner-ca01", password_hash="x", is_active=True, is_superadmin=True),
            User(id=member_id, email="member@example.invalid", username="member-ca01", password_hash="x", is_active=True, is_superadmin=False),
            User(id=inactive_id, email="inactive@example.invalid", username="inactive-ca01", password_hash="x", is_active=False, is_superadmin=True),
            Session(id=owner_session, user_id=owner_id, refresh_token_hash="synthetic", expires_at=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(days=1)),
            Session(id=member_session, user_id=member_id, refresh_token_hash="synthetic", expires_at=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(days=1)),
            Session(id=inactive_session, user_id=inactive_id, refresh_token_hash="synthetic", expires_at=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(days=1)),
        ])
        await db.commit()
    async with alert_db() as db:
        assert await enqueue_privileged_signin(db, member_id, member_session) is None
        assert await enqueue_privileged_signin(db, inactive_id, inactive_session) is None
        forged = User(id=member_id, email="forged@example.invalid", username="forged", password_hash="x", is_active=True, is_superadmin=True)
        assert await enqueue_privileged_signin(db, forged.id, member_session) is None
        stale = User(id=owner_id, email="stale@example.invalid", username="stale", password_hash="x", is_active=True, is_superadmin=False)
        job = await enqueue_privileged_signin(db, stale.id, owner_session)
        assert job is not None and job.kind == "security_privileged_signin"
        assert job.user_id == owner_id and job.idempotency_key == f"security_signin/{owner_session}"
        assert await enqueue_privileged_signin(db, owner_id, owner_session) is job
        await db.rollback()
    async with alert_db() as db:
        assert (await db.execute(select(MailDeliveryJob))).scalars().all() == []


@pytest.mark.asyncio
# covers: BAS-037
async def test_signin_enqueue_commits_with_caller_and_uses_canonical_session_key(alert_db, monkeypatch):
    # covers: BAS-037
    from config import get_settings
    settings = get_settings()
    monkeypatch.setattr(settings, "email_provider", "resend")
    monkeypatch.setattr("config.get_settings", lambda: settings)
    user_id, session_id = str(uuid.uuid4()), str(uuid.uuid4())
    async with alert_db() as db:
        db.add(User(id=user_id, email="owner@example.invalid", username="owner-commit", password_hash="x", is_active=True, is_superadmin=True))
        db.add(Session(id=session_id, user_id=user_id, refresh_token_hash="synthetic", expires_at=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(days=1)))
        await db.flush()
        first = await enqueue_privileged_signin(db, user_id.upper(), session_id.upper())
        again = await enqueue_privileged_signin(db, user_id, session_id)
        assert first.id == again.id
        await db.commit()
    async with alert_db() as db:
        rows = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(rows) == 1 and rows[0].idempotency_key == f"security_signin/{session_id}"


@pytest.mark.asyncio
# covers: BAS-037
async def test_scanner_counts_distinct_requests_across_exact_event_kinds_and_excludes_polling(alert_db):
    # covers: BAS-037
    now = datetime(2026, 10, 17, 12, tzinfo=timezone.utc)
    events = [
        _new_event("http.denied", "request-1", now, "192.0.2.7"),
        _new_event("token.refresh.refused", "request-1", now + timedelta(seconds=1), "192.0.2.7"),
        _new_event("http.denied", "request-2", now + timedelta(seconds=2), "192.0.2.7", "AUTHORIZATION_PENDING"),
        _new_event("api.refusal.reported", "request-3", now + timedelta(seconds=3), "192.0.2.7"),
        _new_event("http.denied", "request-4", now + timedelta(seconds=4), "192.0.2.7"),
        _new_event("api.refusal.reported", "request-5", now + timedelta(seconds=5), "192.0.2.7"),
        _new_event("http.denied", "request-6", now + timedelta(seconds=6), "192.0.2.7"),
    ]
    await _add_events(alert_db, events)
    async with alert_db() as db:
        cursor = await db.get(SecurityAlertCursor, 1)
        cursor.start_event_id = 0
        await db.commit()
    for _ in events:
        assert await process_denial_event(alert_db)
    assert not await process_denial_event(alert_db)
    async with alert_db() as db:
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        cursor = await db.get(SecurityAlertCursor, 1)
        assert len(jobs) == 1 and jobs[0].kind == "security_repeated_denial"
        assert cursor.last_event_id == max(row.id for row in events)


@pytest.mark.asyncio
# covers: BAS-037
async def test_scanner_window_boundary_cooldown_and_unknown_sources(alert_db):
    # covers: BAS-037
    base = datetime(2026, 10, 17, 12, tzinfo=timezone.utc)
    events = [_new_event("http.denied", f"boundary-{i}", base - timedelta(minutes=15) + timedelta(microseconds=1), None) for i in range(5)]
    events += [_new_event("http.denied", f"later-{i}", base + timedelta(minutes=15) + timedelta(seconds=i), None) for i in range(5)]
    await _add_events(alert_db, events)
    for _ in events:
        assert await process_denial_event(alert_db)
    async with alert_db() as db:
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        groups = (await db.execute(select(SecurityAlertGroup))).scalars().all()
        assert len(jobs) == 2 and len(groups) == 1


@pytest.mark.asyncio
# covers: BAS-037
async def test_scanner_checkpoints_unrelated_events_and_preserves_cursor_on_transaction_failure(alert_db, monkeypatch):
    # covers: BAS-037
    now = datetime.now(timezone.utc)
    events = [_new_event("http.denied", f"failure-{i}", now + timedelta(seconds=i), "203.0.113.9") for i in range(5)]
    ids = await _add_events(alert_db, events)
    async with alert_db() as db:
        cursor = await db.get(SecurityAlertCursor, 1)
        before = cursor.last_event_id
        await db.rollback()
    for _ in range(4):
        assert await process_denial_event(alert_db)
    async with alert_db() as db:
        before = (await db.get(SecurityAlertCursor, 1)).last_event_id
    async def fail_enqueue(*args, **kwargs):
        # covers: BAS-037
        raise RuntimeError("synthetic enqueue failure")
    monkeypatch.setattr("services.security_alerts._enqueue_security_notice", fail_enqueue)
    with pytest.raises(RuntimeError, match="synthetic enqueue failure"):
        await process_denial_event(alert_db)
    monkeypatch.undo()
    async with alert_db() as db:
        cursor = await db.get(SecurityAlertCursor, 1)
        assert cursor.last_event_id == before
    assert await process_denial_event(alert_db)
    async with alert_db() as db:
        assert (await db.get(SecurityAlertCursor, 1)).last_event_id == ids[-1]
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(jobs) == 1 and jobs[0].kind == "security_repeated_denial"


@pytest.mark.asyncio
# covers: BAS-037
async def test_activation_cutover_skips_existing_audit_history_but_checkpoints_new_events(alert_db):
    # covers: BAS-037
    old_ids = await _add_events(alert_db, [_new_event("http.denied", "pre-cutover", datetime.now(timezone.utc), "192.0.2.44")])
    async with alert_db() as db:
        cursor = await db.get(SecurityAlertCursor, 1)
        cursor.start_event_id = old_ids[0]
        cursor.last_event_id = old_ids[0]
        await db.commit()
    new_ids = await _add_events(alert_db, [_new_event("account.profile.changed", "post-cutover", datetime.now(timezone.utc), None)])
    assert await process_denial_event(alert_db)
    async with alert_db() as db:
        cursor = await db.get(SecurityAlertCursor, 1)
        assert cursor.start_event_id == old_ids[0] and cursor.last_event_id == new_ids[0]
        assert (await db.execute(select(MailDeliveryJob))).scalars().all() == []


@pytest.mark.asyncio
# covers: BAS-037
async def test_security_jobs_survive_actor_erasure_and_accepted_receipt_is_recovered(alert_db, caplog):
    # covers: BAS-037
    from services import mail_dispatcher
    job = MailDeliveryJob(id=str(uuid.uuid4()), kind="security_privileged_signin", user_id=str(uuid.uuid4()), provider="smtp",
        idempotency_key="security_signin/" + str(uuid.uuid4()), created_at_utc=utc_text(datetime.now(timezone.utc)),
        next_attempt_at_utc=utc_text(datetime.now(timezone.utc)), status="pending")
    async with alert_db() as db:
        db.add(job)
        await db.commit()
    async def prepare(received_job, user):
        # covers: BAS-037
        assert received_job.kind.startswith("security_") and user is None
        return PreparedDelivery({"provider": "smtp", "to": "configured@example.invalid", "subject": "alert", "html": "<p>safe</p>"}, False, None, 5)
    sent=[]
    async def send(prepared, key):
        # covers: BAS-037
        sent.append(key)
        return DeliveryOutcome(True, "provider_accepted", message_id="synthetic-receipt")
    caplog.set_level("INFO", logger="services.mail_delivery")
    assert await process_one(alert_db, prepare, send)
    receipts=[json.loads(record.getMessage()) for record in caplog.records if record.getMessage().startswith('{')]
    assert len(receipts)==1 and receipts[0]["event_kind"]=="security.alert.delivery"
    assert receipts[0]["provider_message_id"]=="synthetic-receipt"
    assert receipts[0]["timestamp"].endswith('Z')
    assert 'configured@example.invalid' not in json.dumps(receipts)
    async with alert_db() as db:
        saved = await db.get(MailDeliveryJob, job.id)
        assert saved.status == "accepted" and saved.provider_message_id == "synthetic-receipt"
        saved.status = "pending"
        await db.commit()
    assert await process_one(alert_db, prepare, send)
    assert len(sent)==1
    async with alert_db() as db:
        assert (await db.get(MailDeliveryJob, job.id)).status == "accepted"


@pytest.mark.asyncio
# covers: BAS-037
async def test_security_payload_uses_only_configured_owner_and_static_fields(alert_db, monkeypatch):
    # covers: BAS-037
    from types import SimpleNamespace
    from config import get_settings
    from services import mail_dispatcher
    settings = get_settings()
    monkeypatch.setattr(settings, "superadmin_email", "owner@example.invalid")
    monkeypatch.setattr(settings, "resend_from", "Bastionary <alerts@example.invalid>")
    monkeypatch.setattr(mail_dispatcher, "get_settings", lambda: settings)
    actor_id = str(uuid.uuid4())
    job = SimpleNamespace(kind="security_privileged_signin", id=str(uuid.uuid4()), user_id=actor_id,
        created_at_utc="2026-10-17T12:00:00.000000Z", provider="resend")
    prepared = await mail_dispatcher.prepare_delivery(job, None)
    repeated = await mail_dispatcher.prepare_delivery(job, None)
    assert prepared.payload["to"] == "owner@example.invalid"
    assert prepared.payload["from_addr"] == "Bastionary <alerts@example.invalid>"
    assert actor_id in prepared.payload["text"] and "owner@example.invalid" not in prepared.payload["text"]
    assert "synthetic" not in repr(prepared.payload).casefold()
    assert prepared.fingerprint("resend") == repeated.fingerprint("resend")
    async with alert_db() as db:
        db.add(MailDeliveryJob(id=job.id, kind=job.kind, user_id=job.user_id, provider=job.provider,
            idempotency_key="security_signin/" + str(uuid.uuid4()), created_at_utc=job.created_at_utc,
            next_attempt_at_utc=job.created_at_utc, status="pending"))
        await db.commit()
    async with alert_db() as db:
        stored = (await db.execute(select(MailDeliveryJob).where(MailDeliveryJob.id == job.id))).scalar_one()
        assert "owner@example.invalid" not in repr(stored) and "<p>" not in repr(stored)
    monkeypatch.setattr(settings, "superadmin_email", "admin@bastionary.dev")
    with pytest.raises(ValueError, match="security_recipient_not_configured"):
        await mail_dispatcher.prepare_delivery(job, None)


@pytest.mark.asyncio
# covers: BAS-037
async def test_two_scanners_do_not_duplicate_event_notice(alert_db):
    # covers: BAS-037
    now = datetime.now(timezone.utc)
    await _add_events(alert_db, [_new_event("http.denied", f"parallel-{i}", now + timedelta(seconds=i), "198.51.100.2") for i in range(5)])
    async def drain():
        # covers: BAS-037
        while await process_denial_event(alert_db):
            pass
    await asyncio.gather(drain(), drain())
    async with alert_db() as db:
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(jobs) == 1


@pytest.mark.asyncio
# covers: BAS-037
async def test_auth_session_writer_enqueues_only_persisted_superadmin_session(alert_db, monkeypatch):
    # covers: BAS-037
    from services import auth
    from config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "email_provider", "resend")
    monkeypatch.setattr("config.get_settings", lambda: settings)
    async def empty_public_claims(db, user_id):
        return {}
    monkeypatch.setattr("services.custom_claims.get_public_claims_for_token", empty_public_claims)
    privileged_id, member_id = str(uuid.uuid4()), str(uuid.uuid4())
    async with alert_db() as db:
        privileged = User(id=privileged_id, email="root@example.invalid", username="writer-root", password_hash="x", is_active=True, is_superadmin=True)
        member = User(id=member_id, email="member@example.invalid", username="writer-member", password_hash="x", is_active=True, is_superadmin=False)
        db.add_all([privileged, member])
        await db.flush()
        privileged_result = await auth._create_session_tokens(db, privileged)
        member_result = await auth._create_session_tokens(db, member)
        privileged_session = (await db.execute(select(Session).where(Session.user_id == privileged_id))).scalar_one()
        member_session = (await db.execute(select(Session).where(Session.user_id == member_id))).scalar_one()
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(jobs) == 1
        assert jobs[0].idempotency_key == f"security_signin/{privileged_session.id}"
        assert privileged_result["refresh_token"] and member_result["refresh_token"]
        await db.commit()

    async with alert_db() as db:
        assert len((await db.execute(select(Session))).scalars().all()) == 2
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(jobs) == 1 and jobs[0].idempotency_key.endswith(str(privileged_session.id))


@pytest.mark.asyncio
# covers: BAS-037
async def test_auth_session_and_alert_follow_caller_rollback(alert_db, monkeypatch):
    # covers: BAS-037
    from services import auth
    async def empty_public_claims(db, user_id):
        return {}
    monkeypatch.setattr("services.custom_claims.get_public_claims_for_token", empty_public_claims)
    user_id = str(uuid.uuid4())
    async with alert_db() as db:
        db.add(User(id=user_id, email="rollback@example.invalid", username="rollback-owner", password_hash="x", is_active=True, is_superadmin=True))
        await db.commit()
    async with alert_db() as db:
        user = await db.get(User, user_id)
        await auth._create_session_tokens(db, user)
        assert len((await db.execute(select(Session))).scalars().all()) == 1
        assert len((await db.execute(select(MailDeliveryJob))).scalars().all()) == 1
        await db.rollback()
    async with alert_db() as db:
        assert await db.get(User, user_id) is not None
        assert (await db.execute(select(Session))).scalars().all() == []
        assert (await db.execute(select(MailDeliveryJob))).scalars().all() == []


@pytest.mark.asyncio
# covers: BAS-037
async def test_command_mfa_success_enqueues_real_session_and_failure_does_not(alert_db, monkeypatch):
    # covers: BAS-037
    from commands import definitions
    owner_id = str(uuid.uuid4())
    async with alert_db() as db:
        owner = User(id=owner_id, email="mfa@example.invalid", username="mfa-owner", password_hash="x", is_active=True, is_superadmin=True)
        db.add(owner)
        await db.commit()
    async def accepted_mfa(db, token, code):
        if code != "valid":
            from utils.errors import AuthError
            raise AuthError("Invalid MFA code")
        return await db.get(User, owner_id)
    monkeypatch.setattr(definitions.mfa_svc, "validate_mfa", accepted_mfa)
    async with alert_db() as db:
        await definitions.mfa_validate(db, None, mfa_token="credential-boundary", code="valid")
        session = (await db.execute(select(Session))).scalar_one()
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(jobs) == 1 and jobs[0].idempotency_key == f"security_signin/{session.id}"
        assert session.user_id == owner_id
        await db.commit()
    async with alert_db() as db:
        from utils.errors import AuthError
        with pytest.raises(AuthError):
            await definitions.mfa_validate(db, None, mfa_token="credential-boundary", code="invalid")
        assert len((await db.execute(select(Session))).scalars().all()) == 1
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(jobs) == 1 and jobs[0].idempotency_key.endswith(str(session.id))


@pytest.mark.asyncio
# covers: BAS-037
async def test_saml_session_enqueues_for_privileged_user(alert_db):
    # covers: BAS-037
    from services.saml_auth import create_saml_session
    owner_id = str(uuid.uuid4())
    async with alert_db() as db:
        owner = User(id=owner_id, email="saml@example.invalid", username="saml-owner", password_hash="x", is_active=True, is_superadmin=True)
        db.add(owner)
        await db.flush()
        await create_saml_session(db, owner)
        session = (await db.execute(select(Session))).scalar_one()
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert session.user_id == owner_id
        assert len(jobs) == 1 and jobs[0].idempotency_key == f"security_signin/{session.id}"
        await db.commit()


@pytest.mark.asyncio
# covers: BAS-037
async def test_magic_link_verification_enqueues_for_privileged_user(alert_db):
    # covers: BAS-037
    from services.magic_link import generate_magic_link, verify_magic_link
    owner_id = str(uuid.uuid4())
    async with alert_db() as db:
        db.add(User(id=owner_id, email="magic@example.invalid", username="magic-owner", password_hash="x", is_active=True, is_superadmin=True))
        await db.commit()
    token = generate_magic_link("magic@example.invalid")
    async with alert_db() as db:
        await verify_magic_link(db, token)
        session = (await db.execute(select(Session))).scalar_one()
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert session.user_id == owner_id
        assert len(jobs) == 1 and jobs[0].idempotency_key == f"security_signin/{session.id}"
        await db.commit()


@pytest.mark.asyncio
# covers: BAS-037
async def test_guest_conversion_creates_nonprivileged_session_without_alert(alert_db):
    # covers: BAS-037
    from services.guest_auth import create_guest_token
    from services.guest_conversion import convert_guest_to_user
    guest = create_guest_token()
    async with alert_db() as db:
        result = await convert_guest_to_user(db, guest["access_token"], "converted@example.invalid", "converted-user", "valid-password")
        session = (await db.execute(select(Session))).scalar_one()
        assert session.user_id == str(result["user_id"])
        assert not (await db.get(User, result["user_id"])).is_superadmin
        assert (await db.execute(select(MailDeliveryJob))).scalars().all() == []
        await db.commit()


@pytest.mark.asyncio
# covers: BAS-037
async def test_refresh_rotation_creates_session_without_signin_alert(alert_db, monkeypatch):
    # covers: BAS-037
    from services import auth
    async def empty_public_claims(db, user_id):
        return {}
    monkeypatch.setattr("services.custom_claims.get_public_claims_for_token", empty_public_claims)
    owner_id = str(uuid.uuid4())
    async with alert_db() as db:
        owner = User(id=owner_id, email="refresh@example.invalid", username="refresh-owner", password_hash="x", is_active=True, is_superadmin=True)
        db.add(owner)
        await db.commit()
    async with alert_db() as db:
        owner = await db.get(User, owner_id)
        tokens = await auth._create_session_tokens(db, owner)
        await db.commit()
    async with alert_db() as db:
        assert len((await db.execute(select(MailDeliveryJob))).scalars().all()) == 1
        rotated = await auth.refresh(db, tokens["refresh_token"])
        active = (await db.execute(select(Session).where(Session.revoked.is_(False)))).scalars().all()
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(active) == 1 and active[0].refresh_token_hash
        assert rotated["refresh_token"]
        assert len(jobs) == 1
        await db.commit()


@pytest.mark.asyncio
# covers: BAS-037
async def test_stateless_enqueue_uses_fresh_privilege_and_isolated_canonical_source_keys(alert_db, monkeypatch):
    # covers: BAS-037
    from config import get_settings
    settings = get_settings()
    monkeypatch.setattr(settings, "email_provider", "ReSeNd")
    monkeypatch.setattr("config.get_settings", lambda: settings)
    owner_id, member_id, inactive_id = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    correlation = str(uuid.uuid4())
    async with alert_db() as db:
        db.add_all([
            User(id=owner_id, email="stateless-owner@example.invalid", username="stateless-owner", password_hash="x", is_active=True, is_superadmin=True),
            User(id=member_id, email="stateless-member@example.invalid", username="stateless-member", password_hash="x", is_active=True, is_superadmin=False),
            User(id=inactive_id, email="stateless-inactive@example.invalid", username="stateless-inactive", password_hash="x", is_active=False, is_superadmin=True),
            Session(id=correlation, user_id=owner_id, refresh_token_hash="synthetic", expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1)),
        ])
        await db.commit()
    async with alert_db() as db:
        assert await enqueue_privileged_stateless_signin(db, member_id, correlation, "email_otp") is None
        assert await enqueue_privileged_stateless_signin(db, inactive_id, correlation, "email_otp") is None
        first = await enqueue_privileged_stateless_signin(db, owner_id.upper(), correlation.upper(), "email_otp")
        again = await enqueue_privileged_stateless_signin(db, owner_id, correlation, "email_otp")
        distinct_source = await enqueue_privileged_stateless_signin(db, owner_id, correlation, "oidc_code")
        session_notice = await enqueue_privileged_signin(db, owner_id, correlation)
        assert first is again and distinct_source.id != first.id
        assert session_notice.idempotency_key == f"security_signin/{correlation}"
        assert first.idempotency_key == f"security_signin/email_otp/{correlation}"
        assert first.provider == "resend" and distinct_source.provider == "resend"
        with pytest.raises(ValueError, match="invalid_security_alert_source"):
            await enqueue_privileged_stateless_signin(db, owner_id, correlation, "raw-source")
        with pytest.raises(ValueError, match="invalid_security_alert_identifier"):
            await enqueue_privileged_stateless_signin(db, owner_id, "not-a-uuid", "email_otp")
        await db.rollback()


@pytest.mark.asyncio
# covers: BAS-037
async def test_successful_email_otp_login_enqueues_and_failure_does_not(alert_db):
    # covers: BAS-037
    from services.email_otp import create_otp, otp_login
    from utils.errors import AuthError
    owner_id = str(uuid.uuid4())
    async with alert_db() as db:
        db.add(User(id=owner_id, email="otp-owner@example.invalid", username="otp-owner", password_hash="x", is_active=True, is_superadmin=True))
        await db.commit()
    async with alert_db() as db:
        # Live root persists OTPs; retained app/ still exposes a synchronous store.
        code = (await create_otp(db, "otp-owner@example.invalid")
                if inspect.iscoroutinefunction(create_otp) else create_otp("otp-owner@example.invalid"))
        await db.commit()
    async with alert_db() as db:
        with pytest.raises(AuthError):
            await otp_login(db, "otp-owner@example.invalid", "bad-code")
        assert (await db.execute(select(MailDeliveryJob))).scalars().all() == []
        await db.rollback()
    async with alert_db() as db:
        result = await otp_login(db, "otp-owner@example.invalid", code)
        assert result["user_id"] == owner_id and result["access_token"]
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        # The OTP sign-in opens a real session, so the alert is keyed by that session.
        assert len(jobs) == 1 and jobs[0].idempotency_key.startswith("security_signin/")
        assert not jobs[0].idempotency_key.startswith("security_signin/email_otp/")
        await db.rollback()
    async with alert_db() as db:
        assert (await db.execute(select(MailDeliveryJob))).scalars().all() == []


@pytest.mark.asyncio
# covers: BAS-037
async def test_device_approval_poll_enqueues_once_and_persists_naive_poll_timestamp(alert_db):
    # covers: BAS-037
    from services.device_auth import approve_device, create_device_authorization, poll_device_token, verify_user_code
    owner_id = str(uuid.uuid4())
    async with alert_db() as db:
        db.add(User(id=owner_id, email="device-owner@example.invalid", username="device-owner", password_hash="x", is_active=True, is_superadmin=True))
        await db.commit()
    async with alert_db() as db:
        grant = await create_device_authorization(db, "test-client")
        assert (await verify_user_code(db, grant["user_code"])) is not None
        assert await approve_device(db, grant["user_code"], owner_id)
        await db.commit()
    async with alert_db() as db:
        result = await poll_device_token(db, grant["device_code"], "test-client")
        assert result["status"] == "approved" and result["user_id"] == owner_id
        assert result["access_token"] and result["refresh_token"]
        row = (await db.execute(select(DeviceAuthGrant))).scalar_one()
        assert row.status == "consumed"
        assert row.last_polled_at is not None and row.last_polled_at.tzinfo is None
        # The grant opens a real session, so the alert is keyed by that session.
        first = (await db.execute(select(MailDeliveryJob))).scalar_one()
        assert first.idempotency_key.startswith("security_signin/")
        assert not first.idempotency_key.startswith("security_signin/device_grant/")
        await db.commit()
    async with alert_db() as db:
        row = (await db.execute(select(DeviceAuthGrant))).scalar_one()
        row.last_polled_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=6)
        await db.commit()
    async with alert_db() as db:
        # RFC 8628: a device code is redeemed once; a replay is refused.
        assert (await poll_device_token(db, grant["device_code"], "test-client"))["error"] == "invalid_grant"
        assert len((await db.execute(select(MailDeliveryJob))).scalars().all()) == 1
    async with alert_db() as db:
        pending = await create_device_authorization(db, "pending-client")
        denied = await create_device_authorization(db, "denied-client")
        expired = await create_device_authorization(db, "expired-client")
        denied_row = (await db.execute(select(DeviceAuthGrant).where(DeviceAuthGrant.device_code == denied["device_code"]))).scalar_one()
        expired_row = (await db.execute(select(DeviceAuthGrant).where(DeviceAuthGrant.device_code == expired["device_code"]))).scalar_one()
        denied_row.status = "denied"
        expired_row.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
        await db.commit()
    async with alert_db() as db:
        assert (await poll_device_token(db, pending["device_code"], "pending-client"))["error"] == "authorization_pending"
        assert (await poll_device_token(db, pending["device_code"], "pending-client"))["error"] == "slow_down"
        assert (await poll_device_token(db, denied["device_code"], "denied-client"))["error"] == "access_denied"
        assert (await poll_device_token(db, expired["device_code"], "expired-client"))["error"] == "expired_token"
        assert len((await db.execute(select(MailDeliveryJob))).scalars().all()) == 1


@pytest.mark.asyncio
# covers: BAS-037
async def test_oidc_authorization_code_exchange_enqueues_only_after_valid_exchange(alert_db, monkeypatch):
    # covers: BAS-037
    from services import oidc_provider
    from utils.security import hash_token
    from utils.errors import AuthError
    owner_id, client_id, code_id = str(uuid.uuid4()), "test-oidc-client", str(uuid.uuid4())
    redirect_uri, raw_secret = "https://client.example.invalid/callback", "synthetic-client-secret"
    verifier = "synthetic-pkce-verifier"
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    async with alert_db() as db:
        db.add(User(id=owner_id, email="oidc-owner@example.invalid", username="oidc-owner", password_hash="x", is_active=True, is_superadmin=True))
        db.add(OIDCClient(id=str(uuid.uuid4()), client_id=client_id, client_secret_hash=hash_token(raw_secret),
            client_name="synthetic client", redirect_uris=redirect_uri, scopes="openid", enabled=True,
            require_consent=False))
        db.add(OIDCAuthorizationCode(id=code_id, code="synthetic-code", client_id=client_id, user_id=owner_id,
            redirect_uri=redirect_uri, scope="openid", code_challenge=challenge,
            code_challenge_method="S256", used=False,
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=5)))
        await db.commit()
    if hasattr(oidc_provider, "_issue_id_token"):
        monkeypatch.setattr(oidc_provider, "_issue_id_token", lambda *args, **kwargs: "opaque-id-token")
    async with alert_db() as db:
        with pytest.raises(AuthError):
            await oidc_provider.token_exchange(db, "synthetic-code", client_id, raw_secret,
                "https://wrong.example.invalid/callback", verifier)
        assert (await db.execute(select(MailDeliveryJob))).scalars().all() == []
        await db.rollback()
    async with alert_db() as db:
        response = await oidc_provider.token_exchange(db, "synthetic-code", client_id, raw_secret, redirect_uri, verifier)
        assert response["access_token"] and response["id_token"]
        auth_code = (await db.execute(select(OIDCAuthorizationCode))).scalar_one()
        jobs = (await db.execute(select(MailDeliveryJob))).scalars().all()
        assert len(jobs) == 1 and jobs[0].idempotency_key == f"security_signin/oidc_code/{auth_code.id}"
        await db.commit()
