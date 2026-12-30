"""Provider adapter and registration boundary coverage for durable welcome mail."""
# covers: BAS-035
from __future__ import annotations

import asyncio
import logging
import smtplib
import ssl

import httpx
import pytest
import pytest_asyncio
from models.mail_delivery import MailDeliveryJob
from models.user import User
from services import mail_dispatcher as mail
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from config import get_settings


def _prepared(provider="resend", **extra):
    # covers: BAS-035
    payload = {
        "provider": provider, "to": "synthetic@example.invalid", "subject": "Welcome",
        "html": "<p>Synthetic welcome</p>", "text": "Synthetic welcome",
        "from_addr": "Bastionary <welcome@example.invalid>", "reply_to": None,
        "smtp_host": "smtp.example.invalid", "smtp_port": 2525,
    }
    payload.update(extra)
    return mail.PreparedDelivery(payload, provider == "resend", 86400 if provider == "resend" else None, 15)


def _response(status, body, headers=None):
    # covers: BAS-035
    return httpx.Response(status, json=body, headers=headers or {})


@pytest.fixture
def resend_client(monkeypatch):
    # covers: BAS-035
    """Keep the real AsyncClient constructor and timeout while injecting MockTransport."""
    original = httpx.AsyncClient
    seen = []

    def factory(*args, **kwargs):
        # covers: BAS-035
        seen.append(kwargs.get("timeout"))
        kwargs["transport"] = httpx.MockTransport(factory.handler)
        return original(*args, **kwargs)

    factory.handler = lambda request: _response(200, {"id": "receipt_1"})
    monkeypatch.setattr(httpx, "AsyncClient", factory)
    settings = get_settings()
    monkeypatch.setattr(settings, "resend_api_key", "synthetic-test-token")
    monkeypatch.setattr(mail, "get_settings", lambda: settings)
    return factory, seen


@pytest.mark.asyncio
# covers: BAS-035
async def test_resend_sends_real_request_shape_idempotency_and_no_recipient_headers(monkeypatch, resend_client):
    # covers: BAS-035
    factory, seen = resend_client
    requests = []

    def respond(request):
        # covers: BAS-035
        requests.append(request)
        return _response(200, {"id": "receipt_1"})

    factory.handler = respond
    prepared = _prepared()
    outcome = await mail._send_resend(prepared, "welcome/42")
    request = requests[0]
    assert request.url == "https://api.resend.com/emails"
    assert request.headers["Idempotency-Key"] == "welcome/42"
    assert request.headers["Authorization"] == "Bearer synthetic-test-token"
    assert "synthetic@example.invalid" not in "\n".join(f"{k}: {v}" for k, v in request.headers.items())
    assert request.read() == httpx.Request("POST", "https://api.resend.com/emails", json={
        "from": "Bastionary <welcome@example.invalid>", "to": ["synthetic@example.invalid"],
        "subject": "Welcome", "html": "<p>Synthetic welcome</p>", "text": "Synthetic welcome",
    }).read()
    assert seen == [15]
    assert (outcome.accepted, outcome.message_id) == (True, "receipt_1")


@pytest.mark.parametrize(("status", "body", "headers", "accepted", "reason", "retryable", "uncertain", "delay"), [
    (200, {}, {}, False, "provider_missing_receipt", False, True, None),
    (429, {"name": "rate_limit_exceeded"}, {"Retry-After": "37"}, False, "provider_retryable", True, False, 37),
    (400, {"name": "invalid_request"}, {}, False, "provider_rejected", False, False, None),
    (409, {"name": "concurrent_idempotent_requests"}, {}, False, "provider_retryable", True, False, None),
    (409, {"name": "invalid_idempotent_request"}, {}, False, "provider_rejected", False, False, None),
])
@pytest.mark.asyncio
# covers: BAS-035
async def test_resend_response_classification(monkeypatch, resend_client, status, body, headers, accepted, reason, retryable, uncertain, delay):
    # covers: BAS-035
    factory, _ = resend_client
    factory.handler = lambda request: _response(status, body, headers)
    outcome = await mail._send_resend(_prepared(), "welcome/response")
    assert (outcome.accepted, outcome.reason_code, outcome.retryable, outcome.uncertain, outcome.retry_after_seconds) == (
        accepted, reason, retryable, uncertain, delay)


@pytest.mark.asyncio
# covers: BAS-035
async def test_resend_timeout_is_uncertain_and_provider_error_pii_is_not_logged_or_returned(monkeypatch, resend_client, caplog):
    # covers: BAS-035
    factory, _ = resend_client
    pii = "synthetic-private-value@example.invalid"

    def timeout(request):
        # covers: BAS-035
        raise httpx.ReadTimeout(f"provider rejected {pii}", request=request)

    factory.handler = timeout
    with caplog.at_level(logging.DEBUG, logger="services.mail_dispatcher"):
        outcome = await mail._send_resend(_prepared(to=pii), "welcome/timeout")
    assert (outcome.reason_code, outcome.uncertain) == ("provider_transport_unconfirmed", True)
    assert pii not in repr(outcome) + caplog.text

    factory.handler = lambda request: _response(400, {"message": f"bad recipient {pii}"})
    with caplog.at_level(logging.DEBUG, logger="services.mail_dispatcher"):
        outcome = await mail._send_resend(_prepared(to=pii), "welcome/error")
    assert (outcome.reason_code, outcome.retryable) == ("provider_rejected", False)
    assert pii not in repr(outcome) + caplog.text


@pytest.mark.asyncio
# covers: BAS-035
async def test_generic_provider_success_receipt_and_ambiguous_failure_have_no_fallback(monkeypatch):
    # covers: BAS-035
    class Adapter:
        async def send(self, **kwargs):
            # covers: BAS-035
            self.kwargs = kwargs
            return self.result

    adapter = Adapter()
    adapter.result = type("Result", (), {"success": True, "message_id": "generic-receipt"})()
    monkeypatch.setattr("services.email.router.get_provider", lambda name: adapter)
    accepted = await mail.send_delivery(_prepared("ses"), "key")
    assert (accepted.accepted, accepted.message_id) == (True, "generic-receipt")
    adapter.result = type("Result", (), {"success": False, "message_id": None})()
    failed = await mail.send_delivery(_prepared("ses"), "key")
    assert (failed.reason_code, failed.uncertain) == ("provider_unconfirmed", True)


@pytest.mark.asyncio
# covers: BAS-035
async def test_smtp_success_passes_exact_recipient_and_rendered_body(monkeypatch):
    # covers: BAS-035
    settings = get_settings()
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.invalid")
    monkeypatch.setattr(settings, "smtp_port", 2525)
    monkeypatch.setattr(mail, "get_settings", lambda: settings)
    observed = []

    def send(settings_arg, message, context):
        # covers: BAS-035
        observed.append((message["To"], message["From"], message["Subject"], message.get_body(preferencelist=("html",)).get_content()))

    monkeypatch.setattr("services.email_service._send_via_smtp", send)
    result = await mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host))
    assert result.accepted
    assert observed == [("synthetic@example.invalid", "Bastionary <welcome@example.invalid>", "Welcome", "<p>Synthetic welcome</p>\n")]


@pytest.mark.asyncio
# covers: BAS-035
async def test_smtp_exception_is_uncertain_and_cancellation_joins_owned_thread(monkeypatch):
    # covers: BAS-035
    settings = get_settings()
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.invalid")
    monkeypatch.setattr(settings, "smtp_port", 2525)
    monkeypatch.setattr(mail, "get_settings", lambda: settings)
    started, _release, finished = asyncio.Event(), asyncio.Event(), asyncio.Event()

    started_loop = asyncio.get_running_loop()
    finished_loop = started_loop
    # threading.Event is used by the worker thread; the async events mark entry/exit.
    import threading
    gate = threading.Event()
    def blocking_send(*args):
        # covers: BAS-035
        started_loop.call_soon_threadsafe(started.set)
        gate.wait()
        finished_loop.call_soon_threadsafe(finished.set)
    monkeypatch.setattr("services.email_service._send_via_smtp", blocking_send)
    pending = asyncio.create_task(mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host)))
    await started.wait()
    pending.cancel()
    await asyncio.sleep(0)
    assert not pending.done()
    gate.set()
    with pytest.raises(asyncio.CancelledError):
        await pending
    assert finished.is_set()

    def failed(*args):
        # covers: BAS-035
        raise OSError("synthetic smtp failure")
    monkeypatch.setattr("services.email_service._send_via_smtp", failed)
    result = await mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host))
    assert (result.reason_code, result.uncertain) == ("smtp_unconfirmed", True)


@pytest.mark.asyncio
# covers: BAS-035
async def test_smtp_unsupported_tls_and_local_auth_compatibility(monkeypatch):
    # covers: BAS-035
    settings = get_settings()
    monkeypatch.setattr(settings, "smtp_host", "localhost")
    monkeypatch.setattr(settings, "smtp_port", 2525)
    monkeypatch.setattr(mail, "get_settings", lambda: settings)
    calls = []

    def unsupported(settings_arg, message, context, **kwargs):
        calls.append((context, kwargs.get("use_auth", True)))
        if len(calls) == 1:
            raise smtplib.SMTPNotSupportedError("STARTTLS unavailable")

    monkeypatch.setattr("services.email_service._send_via_smtp", unsupported)
    assert (await mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host))).accepted
    assert calls == [(calls[0][0], True), (None, True)]

    calls.clear()
    def local_auth(settings_arg, message, context, **kwargs):
        calls.append((context, kwargs.get("use_auth", True)))
        if kwargs.get("use_auth", True):
            raise smtplib.SMTPAuthenticationError(535, b"denied")
    monkeypatch.setattr("services.email_service._send_via_smtp", local_auth)
    assert (await mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host))).accepted
    assert len(calls) == 2 and calls[0][1] is True and calls[1] == (calls[0][0], False)

    monkeypatch.setattr(settings, "smtp_host", "smtp.example.invalid")
    calls.clear()
    assert (await mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host))).uncertain
    assert len(calls) == 1


@pytest.mark.asyncio
# covers: BAS-035
async def test_smtp_certificate_and_ambiguous_failures_do_not_retry_remotely_or_after_data(monkeypatch):
    # covers: BAS-035
    settings = get_settings()
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.invalid")
    monkeypatch.setattr(settings, "smtp_port", 2525)
    monkeypatch.setattr(mail, "get_settings", lambda: settings)
    calls = []
    def remote_cert(settings_arg, message, context, **kwargs):
        calls.append((context, kwargs))
        raise ssl.SSLCertVerificationError("synthetic certificate failure")
    monkeypatch.setattr("services.email_service._send_via_smtp", remote_cert)
    result = await mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host))
    assert result.uncertain and len(calls) == 1

    monkeypatch.setattr(settings, "smtp_host", "127.0.0.1")
    calls.clear()
    def local_cert(settings_arg, message, context, **kwargs):
        calls.append((context, kwargs.get("use_auth", True)))
        if len(calls) == 1:
            raise ssl.SSLCertVerificationError("synthetic certificate failure")
    monkeypatch.setattr("services.email_service._send_via_smtp", local_cert)
    assert (await mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host))).accepted
    assert len(calls) == 2 and calls[1][0].verify_mode == ssl.CERT_NONE

    monkeypatch.setattr(settings, "smtp_host", "smtp.example.invalid")
    calls.clear()
    def ambiguous(settings_arg, message, context, **kwargs):
        calls.append((context, kwargs))
        raise smtplib.SMTPDataError(451, b"uncertain")
    monkeypatch.setattr("services.email_service._send_via_smtp", ambiguous)
    result = await mail._send_smtp(_prepared("smtp", smtp_host=settings.smtp_host))
    assert result.uncertain and len(calls) == 1


@pytest_asyncio.fixture
# covers: BAS-035
async def registration_db(tmp_path, monkeypatch):
    # covers: BAS-035
    from database import create_database_engine
    from models.audit import AuditLog
    engine = create_database_engine("sqlite+aiosqlite:///" + str(tmp_path / "mail-registration.sqlite"))
    async with engine.begin() as connection:
        await connection.run_sync(User.__table__.create)
        await connection.run_sync(MailDeliveryJob.__table__.create)
        await connection.run_sync(AuditLog.__table__.create)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    # Bypass only registration hooks; this test never invokes captcha/risk/hook systems.
    async def no_hooks(db, trigger, payload):
        # covers: BAS-035
        return None
    monkeypatch.setattr("services.auth._run_hooks", no_hooks)
    settings = get_settings()
    monkeypatch.setattr(settings, "email_provider", "resend")
    monkeypatch.setattr(settings, "enable_public_registration", True)
    monkeypatch.setattr("config.get_settings", lambda: settings)
    monkeypatch.setattr("routers.auth.is_captcha_enabled", lambda: False)
    async def no_external_audit_stream(*args, **kwargs):
        # covers: BAS-035
        return None
    monkeypatch.setattr("services.compliance.stream_audit_entry", no_external_audit_stream)
    async def legacy_send_must_not_run(*args, **kwargs):
        # covers: BAS-035
        pytest.fail("registration must enqueue instead of sending legacy welcome mail")
    monkeypatch.setattr("services.email_service.send_welcome_email", legacy_send_must_not_run, raising=False)
    try:
        yield factory
    finally:
        await engine.dispose()


@pytest.mark.asyncio
# covers: BAS-035
async def test_register_producer_adds_job_to_caller_transaction_without_committing(registration_db):
    # covers: BAS-035
    from services.auth import register

    async with registration_db() as session:
        user = await register(session, "synthetic-register@example.invalid", "synthetic-register", "synthetic-password")
        # Reads from a distinct connection/session cannot observe uncommitted rows.
        async with registration_db() as observer:
            assert await observer.scalar(select(User.id).where(User.id == user.id)) is None
        assert await session.scalar(select(MailDeliveryJob.id).where(MailDeliveryJob.user_id == user.id)) is not None
        await session.rollback()
    async with registration_db() as observer:
        assert await observer.scalar(select(User.id).where(User.email == "synthetic-register@example.invalid")) is None


@pytest.mark.asyncio
# covers: BAS-035
async def test_register_enqueue_failure_rolls_back_with_registration(registration_db, monkeypatch):
    # covers: BAS-035
    from services.auth import register

    async def fail_enqueue(*args, **kwargs):
        # covers: BAS-035
        raise RuntimeError("synthetic queue failure")
    monkeypatch.setattr("services.mail_delivery.enqueue_welcome", fail_enqueue)
    async with registration_db() as session:
        with pytest.raises(RuntimeError, match="synthetic queue failure"):
            await register(session, "synthetic-rollback@example.invalid", "synthetic-rollback", "synthetic-password")
        await session.rollback()
    async with registration_db() as observer:
        assert await observer.scalar(select(User.id).where(User.email == "synthetic-rollback@example.invalid")) is None
        assert await observer.scalar(select(MailDeliveryJob.id)) is None


async def _registration_route(surface, session, suffix):
    # covers: BAS-035
    import inspect

    from starlette.requests import Request
    params = {"email": f"synthetic-{suffix}@example.com", "username": f"synthetic-{suffix}", "password": "synthetic-password"}
    request = Request({"type": "http", "method": "POST", "path": "/api/v1/execute",
        "headers": [], "client": ("127.0.0.1", 1234), "server": ("localhost", 80), "scheme": "http"})
    if surface == "rest":
        from routers.auth import register
        from schemas.auth import RegisterParams
        return await register(RegisterParams(**params), request, session)
    import commands.definitions  # noqa: F401 - registers AUTH.REGISTER when run alone
    from routers.execute import execute_command
    from schemas.common import CommandRequest
    return await inspect.unwrap(execute_command)(CommandRequest(command="AUTH.REGISTER", params=params), request, session, None)


@pytest.mark.parametrize("surface", ["rest", "command"])
@pytest.mark.asyncio
async def test_registration_response_has_committed_user_queue_and_audit(registration_db, surface):
    # covers: BAS-035
    from models.audit import AuditLog
    async with registration_db() as session:
        response = await _registration_route(surface, session, surface)
        assert response["ok"] is True
        # This read precedes the request session's exit/teardown commit.
        async with registration_db() as observer:
            user = (await observer.scalars(select(User))).one()
            assert await observer.scalar(select(MailDeliveryJob.id).where(MailDeliveryJob.user_id == user.id))
            assert await observer.scalar(select(AuditLog.id).where(AuditLog.command == "AUTH.REGISTER", AuditLog.result == "success"))
        await session.rollback()  # response remains durable even without teardown commit


@pytest.mark.parametrize("surface", ["rest", "command"])
@pytest.mark.asyncio
async def test_registration_commit_failure_cannot_return_success(registration_db, surface):
    # covers: BAS-035
    from sqlalchemy.ext.asyncio import AsyncSession
    class FailedCommit(AsyncSession):
        async def commit(self):
            # covers: BAS-035
            raise RuntimeError("synthetic commit failure")
    factory = async_sessionmaker(registration_db.kw["bind"], class_=FailedCommit, expire_on_commit=False)
    async with factory() as session:
        with pytest.raises(RuntimeError, match="synthetic commit failure"):
            await _registration_route(surface, session, "failed-" + surface)
        await session.rollback()
    async with registration_db() as observer:
        assert await observer.scalar(select(User.id)) is None
        assert await observer.scalar(select(MailDeliveryJob.id)) is None
