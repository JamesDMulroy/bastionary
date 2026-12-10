"""Behavioral PostgreSQL integration coverage for the durable mail core."""
# covers: BAS-035
import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from models.mail_delivery import MailDeliveryAttempt, MailDeliveryJob
from models.user import User
from services.mail_delivery import DeliveryOutcome, PreparedDelivery, enqueue_welcome, process_one


@pytest_asyncio.fixture
# covers: BAS-035
async def pg_core():
    # covers: BAS-035
    """Create all test objects in a verified, random schema in the test database."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is required for PostgreSQL queue integration tests")
    schema = "mail_core_" + uuid.uuid4().hex
    engine = create_async_engine(url)
    created = False
    try:
        async with engine.connect() as conn:
            assert await conn.scalar(text("SELECT current_database()")) == "bastionary_test"
            assert await conn.scalar(text("SELECT current_user")) == "bastionary-test"
            await conn.execute(text(f'CREATE SCHEMA "{schema}"'))
            await conn.commit()
            created = True
        isolated = engine.execution_options(schema_translate_map={None: schema})
        async with isolated.begin() as conn:
            await conn.run_sync(lambda sync: User.__table__.create(sync))
            await conn.run_sync(lambda sync: MailDeliveryJob.__table__.create(sync))
            await conn.run_sync(lambda sync: MailDeliveryAttempt.__table__.create(sync))
        yield async_sessionmaker(isolated, expire_on_commit=False)
    finally:
        await engine.dispose()
        if created:
            cleanup = create_async_engine(url)
            try:
                async with cleanup.begin() as conn:
                    assert await conn.scalar(text("SELECT current_database()")) == "bastionary_test"
                    assert await conn.scalar(text("SELECT current_user")) == "bastionary-test"
                    await conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            finally:
                await cleanup.dispose()


class Clock:
    def __init__(self):
        # covers: BAS-035
        self.value = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def __call__(self):
        # covers: BAS-035
        return self.value

    def advance(self, seconds):
        # covers: BAS-035
        self.value += timedelta(seconds=seconds)


class ResendFake:
    """Provider fake that deduplicates effects by provider idempotency key."""
    def __init__(self):
        # covers: BAS-035
        self.effects = {}
        self.keys = []
        self.payloads = []

    async def send(self, prepared, key):
        # covers: BAS-035
        self.keys.append(key)
        self.payloads.append(prepared.payload)
        self.effects.setdefault(key, "receipt-" + str(len(self.effects) + 1))
        return DeliveryOutcome(True, "accepted", self.effects[key])


def _prepared(payload=None, *, idempotent=True, window=86400, timeout=15):
    # covers: BAS-035
    return PreparedDelivery(payload or {"to": "synthetic@example.invalid", "subject": "Welcome", "text": "Synthetic welcome"}, idempotent, window if idempotent else None, timeout)


async def _user(session, *, active=True):
    # covers: BAS-035
    user = User(email=f"synthetic-{uuid.uuid4()}@example.invalid", username=f"synthetic-{uuid.uuid4().hex}", password_hash="synthetic-hash", is_active=active)
    session.add(user)
    await session.flush()
    return user


async def _enqueue(factory, *, active=True, now=None):
    # covers: BAS-035
    async with factory() as session:
        user = await _user(session, active=active)
        job = await enqueue_welcome(session, user.id, "resend", now=now or (lambda: datetime(2026, 1, 1, tzinfo=timezone.utc)))
        await session.commit()
        return job.id, user.id


async def _job(factory, job_id):
    # covers: BAS-035
    async with factory() as session:
        return await session.get(MailDeliveryJob, job_id)


async def _attempts(factory, job_id):
    # covers: BAS-035
    async with factory() as session:
        return list((await session.scalars(select(MailDeliveryAttempt).where(MailDeliveryAttempt.job_id == job_id).order_by(MailDeliveryAttempt.started_at_utc, MailDeliveryAttempt.id))).all())


async def _prepare(job, user):
    # covers: BAS-035
    return _prepared({"to": user.email, "subject": "Welcome", "text": "Synthetic welcome"})


@pytest.mark.asyncio
# covers: BAS-035
async def test_enqueue_is_transactional_deduplicated_and_rollback_is_observable(pg_core):
    # covers: BAS-035
    async with pg_core() as session:
        user = await _user(session)
        user_id = user.id
        first = await enqueue_welcome(session, user_id, "resend")
        first_id = first.id
        again = await enqueue_welcome(session, user_id, "resend")
        assert again.id == first_id
        await session.rollback()
    async with pg_core() as session:
        assert await session.scalar(select(MailDeliveryJob.id).where(MailDeliveryJob.id == first_id)) is None
        recreated = await enqueue_welcome(session, user_id, "resend")
        duplicate = await enqueue_welcome(session, user_id, "resend")
        assert recreated.id == duplicate.id
        await session.commit()


@pytest.mark.asyncio
# covers: BAS-035
async def test_accepted_is_not_sent_again(pg_core):
    # covers: BAS-035
    clock, provider = Clock(), ResendFake()
    job_id, _ = await _enqueue(pg_core, now=clock)
    assert await process_one(pg_core, _prepare, provider.send, now=clock)
    clock.advance(1)
    assert await process_one(pg_core, _prepare, provider.send, now=clock) is False
    assert len(provider.keys) == 1
    assert (await _job(pg_core, job_id)).status == "accepted"


@pytest.mark.asyncio
# covers: BAS-035
async def test_skip_locked_second_worker_skips_held_row(pg_core):
    # covers: BAS-035
    clock, entered, release = Clock(), asyncio.Event(), asyncio.Event()
    job_id, _ = await _enqueue(pg_core, now=clock)
    calls = []

    async def blocked(prepared, key):
        # covers: BAS-035
        calls.append(key)
        entered.set()
        await release.wait()
        return DeliveryOutcome(True, "accepted", "concurrent-receipt")

    first = asyncio.create_task(process_one(pg_core, _prepare, blocked, now=clock))
    reached_sender = asyncio.create_task(entered.wait())
    try:
        done, _ = await asyncio.wait((first, reached_sender), return_when=asyncio.FIRST_COMPLETED)
        if first in done:
            await first
            pytest.fail("consumer completed before entering sender")
        assert await process_one(pg_core, _prepare, blocked, now=clock) is False
        assert calls == [f"welcome/{(await _job(pg_core, job_id)).user_id}"]
    finally:
        release.set()
        reached_sender.cancel()
        await asyncio.gather(reached_sender, return_exceptions=True)
        await asyncio.gather(first, return_exceptions=True)
    assert await first is True
    assert len(calls) == 1


@pytest.mark.asyncio
# covers: BAS-035
async def test_permanent_rejection_moves_to_needs_review(pg_core):
    # covers: BAS-035
    clock, job_id = Clock(), None
    job_id, _ = await _enqueue(pg_core, now=clock)
    async def reject(prepared, key):
        # covers: BAS-035
        return DeliveryOutcome(False, "invalid_recipient")
    assert await process_one(pg_core, _prepare, reject, now=clock)
    job = await _job(pg_core, job_id)
    assert (job.status, job.reason_code) == ("needs_review", "invalid_recipient")
    assert (await _attempts(pg_core, job_id))[0].outcome == "rejected_permanent"


@pytest.mark.asyncio
# covers: BAS-035
async def test_retry_uses_same_key_payload_and_retry_after_schedule(pg_core):
    # covers: BAS-035
    clock, provider = Clock(), ResendFake()
    job_id, _ = await _enqueue(pg_core, now=clock)
    async def retry(prepared, key):
        # covers: BAS-035
        provider.keys.append(key)
        provider.payloads.append(prepared.payload)
        return DeliveryOutcome(False, "rate_limited", retryable=True, retry_after_seconds=37)
    assert await process_one(pg_core, _prepare, retry, now=clock)
    first = await _job(pg_core, job_id)
    assert first.status == "retry"
    assert datetime.fromisoformat(first.next_attempt_at_utc.replace("Z", "+00:00")) == clock.value + timedelta(seconds=37)
    clock.advance(37)
    assert await process_one(pg_core, _prepare, provider.send, now=clock)
    assert provider.keys[0] == provider.keys[1] == f"welcome/{first.user_id}"
    assert provider.payloads[0] == provider.payloads[1]
    assert (await _job(pg_core, job_id)).status == "accepted"


@pytest.mark.asyncio
# covers: BAS-035
async def test_cancellation_after_provider_effect_recovers_with_idempotency(pg_core):
    # covers: BAS-035
    clock, provider = Clock(), ResendFake()
    job_id, _ = await _enqueue(pg_core, now=clock)
    effect_done = asyncio.Event()

    async def cancel_after_effect(prepared, key):
        # covers: BAS-035
        await provider.send(prepared, key)
        effect_done.set()
        raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        await process_one(pg_core, _prepare, cancel_after_effect, now=clock)
    await effect_done.wait()
    clock.advance(1)
    assert await process_one(pg_core, _prepare, provider.send, now=clock)
    assert len(provider.effects) == 1
    assert len(provider.keys) == 2 and provider.keys[0] == provider.keys[1]
    assert (await _job(pg_core, job_id)).status == "accepted"


class FailPrimaryCommitSession(AsyncSession):
    failed = False
    async def commit(self):
        # covers: BAS-035
        if not type(self).failed:
            type(self).failed = True
            raise RuntimeError("injected primary commit failure")
        await super().commit()


@pytest.mark.asyncio
# covers: BAS-035
async def test_accepted_receipt_survives_primary_commit_failure_and_reconciles(pg_core):
    # covers: BAS-035
    clock, provider = Clock(), ResendFake()
    job_id, _ = await _enqueue(pg_core, now=clock)
    FailPrimaryCommitSession.failed = False
    broken_factory = async_sessionmaker(pg_core.kw["bind"], class_=FailPrimaryCommitSession, expire_on_commit=False)
    with pytest.raises(RuntimeError, match="injected primary commit failure"):
        await process_one(broken_factory, _prepare, provider.send, attempt_factory=pg_core, now=clock)
    receipts = await _attempts(pg_core, job_id)
    assert len(receipts) == 1 and receipts[0].outcome == "accepted"
    clock.advance(1)
    assert await process_one(pg_core, _prepare, provider.send, attempt_factory=pg_core, now=clock)
    assert len(provider.keys) == 1
    assert (await _job(pg_core, job_id)).status == "accepted"


@pytest.mark.asyncio
# covers: BAS-035
async def test_changed_payload_is_quarantined(pg_core):
    # covers: BAS-035
    clock, provider, job_id = Clock(), ResendFake(), None
    job_id, _ = await _enqueue(pg_core, now=clock)
    async def cancelled(prepared, key):
        # covers: BAS-035
        raise asyncio.CancelledError
    with pytest.raises(asyncio.CancelledError):
        await process_one(pg_core, _prepare, cancelled, now=clock)
    async def changed(job, user):
        # covers: BAS-035
        return _prepared({"to": user.email, "subject": "Different", "text": "Synthetic welcome"})
    clock.advance(1)
    assert await process_one(pg_core, changed, provider.send, now=clock)
    job = await _job(pg_core, job_id)
    assert (job.status, job.reason_code) == ("needs_review", "payload_changed")
    assert provider.keys == []


@pytest.mark.asyncio
# covers: BAS-035
async def test_idempotency_window_expiry_quarantines_prepared_only_attempt(pg_core):
    # covers: BAS-035
    clock, job_id = Clock(), None
    job_id, _ = await _enqueue(pg_core, now=clock)
    async def cancelled(prepared, key):
        # covers: BAS-035
        raise asyncio.CancelledError
    with pytest.raises(asyncio.CancelledError):
        await process_one(pg_core, _prepare, cancelled, now=clock)
    assert (await _attempts(pg_core, job_id))[0].outcome == "prepared"
    clock.advance(86400 - 15)
    async def must_not_send(prepared, key):
        # covers: BAS-035
        pytest.fail("expired idempotency window must prevent provider I/O")
    assert await process_one(pg_core, _prepare, must_not_send, now=clock)
    assert (await _job(pg_core, job_id)).reason_code == "idempotency_window_expiring"
    assert len(await _attempts(pg_core, job_id)) == 1


@pytest.mark.asyncio
# covers: BAS-035
async def test_non_idempotent_prepared_only_attempt_needs_review_without_resend(pg_core):
    # covers: BAS-035
    clock, job_id, sends = Clock(), None, []
    job_id, _ = await _enqueue(pg_core, now=clock)
    async def cancelled(prepared, key):
        # covers: BAS-035
        sends.append(key)
        raise asyncio.CancelledError
    async def prepare(job, user):
        # covers: BAS-035
        return _prepared({"to": user.email, "subject": "Welcome", "text": "Synthetic welcome"}, idempotent=False)
    with pytest.raises(asyncio.CancelledError):
        await process_one(pg_core, prepare, cancelled, now=clock)
    assert len(sends) == 1
    assert (await _attempts(pg_core, job_id))[0].outcome == "prepared"
    clock.advance(2)
    async def should_not_send(prepared, key):
        # covers: BAS-035
        sends.append(key)
        return DeliveryOutcome(True, "accepted", "unexpected")
    assert await process_one(pg_core, prepare, should_not_send, now=clock)
    assert len(sends) == 1
    assert (await _job(pg_core, job_id)).reason_code == "non_idempotent_uncertain"


@pytest.mark.asyncio
# covers: BAS-035
async def test_inactive_user_cancels_before_provider_io(pg_core):
    # covers: BAS-035
    clock, provider = Clock(), ResendFake()
    job_id, _ = await _enqueue(pg_core, active=False, now=clock)
    assert await process_one(pg_core, _prepare, provider.send, now=clock)
    assert (await _job(pg_core, job_id)).status == "cancelled"
    assert provider.keys == []


@pytest.mark.asyncio
# covers: BAS-035
async def test_ledger_commit_failure_prevents_provider_io(pg_core):
    # covers: BAS-035
    clock, provider = Clock(), ResendFake()
    job_id, _ = await _enqueue(pg_core, now=clock)

    class FailLedgerSession(AsyncSession):
        async def commit(self):
            # covers: BAS-035
            raise RuntimeError("injected ledger commit failure")

    failed_ledger = async_sessionmaker(pg_core.kw["bind"], class_=FailLedgerSession, expire_on_commit=False)
    with pytest.raises(RuntimeError, match="injected ledger commit failure"):
        await process_one(pg_core, _prepare, provider.send, attempt_factory=failed_ledger, now=clock)
    assert provider.keys == []
    assert await _attempts(pg_core, job_id) == []


@pytest.mark.asyncio
# covers: BAS-035
async def test_ledger_rows_contain_no_address_or_message_body(pg_core):
    # covers: BAS-035
    clock, provider = Clock(), ResendFake()
    job_id, _ = await _enqueue(pg_core, now=clock)
    await process_one(pg_core, _prepare, provider.send, now=clock)
    rows = await _attempts(pg_core, job_id)
    assert len(rows) == 1
    row = rows[0]
    assert row.outcome == "accepted"
    assert not hasattr(row, "email") and not hasattr(row, "payload") and not hasattr(row, "body")
    assert set(row.__table__.columns.keys()) == {
        "id", "job_id", "started_at_utc", "provider", "idempotency_key", "payload_sha256",
        "outcome", "reason_code", "provider_message_id",
    }


@pytest.mark.asyncio
# covers: BAS-035
async def test_nonfinite_preparation_timing_is_quarantined(pg_core):
    # covers: BAS-035
    clock, job_id, sends = Clock(), None, []
    job_id, _ = await _enqueue(pg_core, now=clock)

    async def invalid_timing(job, user):
        # covers: BAS-035
        return _prepared({"to": user.email, "subject": "Welcome", "text": "Synthetic welcome"}, timeout=float("inf"))

    async def sender(prepared, key):
        # covers: BAS-035
        sends.append(key)
        return DeliveryOutcome(True, "accepted", "unexpected")

    await process_one(pg_core, invalid_timing, sender, now=clock)
    assert sends == []
    job = await _job(pg_core, job_id)
    assert (job.status, job.reason_code) == ("needs_review", "prepare_failed")


@pytest.mark.asyncio
# covers: BAS-035
async def test_retry_timestamp_overflow_preserves_job_for_review(pg_core):
    # covers: BAS-035
    clock, job_id, sends = Clock(), None, []
    job_id, _ = await _enqueue(pg_core, now=clock)

    async def overflow(prepared, key):
        # covers: BAS-035
        sends.append(key)
        return DeliveryOutcome(False, "retry_later", retryable=True, retry_after_seconds=1e300)

    await process_one(pg_core, _prepare, overflow, now=clock)
    job = await _job(pg_core, job_id)
    assert sends and (job.status, job.reason_code) == ("needs_review", "invalid_retry_delay")
    assert (await _attempts(pg_core, job_id))[0].outcome == "rejected_retryable"
