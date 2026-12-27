"""Cloudflare delivery contracts; every HTTP request uses an in-memory transport."""
import json
from types import SimpleNamespace

import httpx
import pytest

from services.email.cloudflare_adapter import CloudflareAdapter
from services.email.router import get_provider, registered_names
from services.mail_delivery import PreparedDelivery
from services import mail_dispatcher

ACCOUNT = "a" * 32
RECIPIENT = "recipient@example.test"


@pytest.fixture
def settings(monkeypatch):
    value = SimpleNamespace(cloudflare_account_id=ACCOUNT,
        cloudflare_email_token="unit-test-token", cloudflare_from="Sender <sender@example.test>",
        email_from="", superadmin_email="admin@example.test")
    monkeypatch.setattr(CloudflareAdapter, "_settings", lambda self: value)
    monkeypatch.setattr(mail_dispatcher, "get_settings", lambda: value)
    return value


@pytest.fixture
def transport(monkeypatch):
    original = httpx.AsyncClient
    requests = []

    def install(response=None, failure=None):
        def handler(request):
            requests.append(request)
            if failure:
                raise failure("synthetic transport failure", request=request)
            return response
        monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs:
            original(transport=httpx.MockTransport(handler), **kwargs))
        return requests
    return install


def accepted(*, queued=False, rejected=None):
    result = {"message_id": "<fixture@example.test>", "delivered": [], "queued": [],
              "permanent_bounces": [], "suppressed_recipients": []}
    result[rejected or ("queued" if queued else "delivered")] = [RECIPIENT]
    return {"success": True, "errors": [], "result": result}


async def send(**kwargs):
    return await CloudflareAdapter().send(to=RECIPIENT, subject="Fixture", html="<p>Fixture</p>", **kwargs)


def test_provider_registered_and_requires_account_and_token(settings):
    assert "cloudflare" in registered_names()
    assert get_provider("cloudflare").name == "cloudflare"
    settings.cloudflare_email_token = ""
    assert not CloudflareAdapter().is_available()
    settings.cloudflare_email_token = "unit-test-token"
    settings.cloudflare_account_id = "../another-account"
    assert not CloudflareAdapter().is_available()


@pytest.mark.asyncio
@pytest.mark.parametrize("queued", [False, True])
async def test_accepts_documented_delivery_receipt(settings, transport, queued):
    requests = transport(httpx.Response(200, json=accepted(queued=queued)))
    result = await send(text="Fixture", reply_to="Support <help@example.test>")
    assert result.success and result.message_id == "<fixture@example.test>"
    assert len(requests) == 1
    request = requests[0]
    assert str(request.url) == f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/email/sending/send"
    assert request.headers["Authorization"] == "Bearer unit-test-token"
    body = json.loads(request.content)
    assert body["from"] == {"name": "Sender", "address": "sender@example.test"}
    assert body["reply_to"] == {"name": "Support", "address": "help@example.test"}
    assert body["to"] == [RECIPIENT]
    assert body["text"] == "Fixture"
    assert RECIPIENT not in json.dumps(result.raw)
    assert "unit-test-token" not in repr(result)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["permanent_bounces", "suppressed_recipients"])
async def test_does_not_report_a_bounced_or_suppressed_recipient_as_sent(settings, transport, kind):
    transport(httpx.Response(200, json=accepted(rejected=kind)))
    result = await send()
    assert not result.success
    assert not result.raw["retryable"] and not result.raw["uncertain"]


@pytest.mark.asyncio
@pytest.mark.parametrize("status,code,retryable", [
    (403, "email.sender_not_configured", False),
    (403, "email.recipient_plan_restricted", False),
    (409, "email.sending_not_ready", True),
    (429, "throttled", True),
    (503, "authentication.upstream", True),
])
async def test_classifies_only_documented_no_send_errors(settings, transport, status, code, retryable):
    requests = transport(httpx.Response(status, headers={"Retry-After": "30"}, json={
        "success": False, "errors": [{"message": "email.sending.error." + code}], "result": None}))
    result = await send()
    assert not result.success and not result.raw["uncertain"]
    assert result.raw["retryable"] is retryable
    assert result.raw["retry_after_seconds"] == 30
    assert len(requests) == 1  # adapter does not retry or fall back itself


@pytest.mark.asyncio
async def test_timeout_is_uncertain_and_never_automatically_resent(settings, transport):
    requests = transport(failure=httpx.ReadTimeout)
    result = await send()
    assert not result.success and result.raw["uncertain"] and not result.raw["retryable"]
    assert len(requests) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("response", [
    httpx.Response(502, text="upstream echoed private body and unit-test-token"),
    httpx.Response(200, json={"success": True, "result": {"message_id": "missing-status"}}),
    httpx.Response(200, json={"success": True, "result": None}),
    httpx.Response(403, json={"success": False, "result": None,
        "errors": [{"message": "private body and unit-test-token"}]}),
])
async def test_unconfirmed_responses_are_private_and_require_review(settings, transport, response):
    transport(response)
    result = await send()
    assert not result.success and result.raw["uncertain"] and not result.raw["retryable"]
    assert "private body" not in repr(result) and "unit-test-token" not in repr(result)


@pytest.mark.asyncio
async def test_missing_configuration_and_header_injection_never_contact_provider(settings, transport):
    requests = transport(httpx.Response(200, json=accepted()))
    settings.cloudflare_email_token = ""
    result = await send()
    assert not result.success and not result.raw["uncertain"]
    settings.cloudflare_email_token = "unit-test-token"
    result = await send(from_addr="sender@example.test\r\nBcc: hidden@example.test")
    assert not result.success and not result.raw["uncertain"]
    assert requests == []


def prepared():
    return PreparedDelivery({"provider": "cloudflare", "cloudflare_account_id": ACCOUNT,
        "to": RECIPIENT, "subject": "Fixture", "html": "<p>Fixture</p>", "text": None,
        "from_addr": "sender@example.test", "reply_to": None}, False, None, 30.0)


@pytest.mark.asyncio
async def test_durable_dispatcher_preserves_retryable_rejection(settings, transport):
    transport(httpx.Response(429, headers={"Retry-After": "11"}, json={"success": False,
        "result": None, "errors": [{"message": "email.sending.error.throttled"}]}))
    outcome = await mail_dispatcher.send_delivery(prepared(), "stable-fixture-id")
    assert not outcome.accepted and outcome.retryable and not outcome.uncertain
    assert outcome.retry_after_seconds == 11


@pytest.mark.asyncio
async def test_durable_dispatcher_refuses_changed_account_routing(settings, transport):
    requests = transport(httpx.Response(200, json=accepted()))
    settings.cloudflare_account_id = "b" * 32
    outcome = await mail_dispatcher.send_delivery(prepared(), "stable-fixture-id")
    assert not outcome.accepted and outcome.reason_code == "provider_routing_changed"
    assert requests == []


@pytest.mark.asyncio
async def test_preparation_fingerprints_routing_without_promising_idempotency(settings, monkeypatch):
    from services import email_service
    monkeypatch.setattr(email_service, "render_template", lambda name: "<p>Welcome fixture</p>")
    job = SimpleNamespace(provider="cloudflare", kind="welcome")
    result = await mail_dispatcher.prepare_delivery(job, SimpleNamespace(email=RECIPIENT))
    assert result.payload["cloudflare_account_id"] == ACCOUNT
    assert "unit-test-token" not in repr(result)
    assert result.supports_idempotency is False and result.idempotency_window_seconds is None


@pytest.mark.asyncio
@pytest.mark.parametrize("error_code", ["internal_server", "not_implemented"])
async def test_http500_cannot_prove_no_delivery_and_must_not_be_retried(settings, transport, error_code):
    # The provider documents these as server errors, without the explicit
    # no-message-sent guarantee given for sending_not_ready (409).
    requests = transport(httpx.Response(500, headers={"Retry-After": "30"}, json={
        "success": False, "result": None,
        "errors": [{"message": "email.sending.error." + error_code}]}))
    outcome = await mail_dispatcher.send_delivery(prepared(), "stable-fixture-id")
    assert not outcome.accepted
    assert outcome.uncertain
    assert not outcome.retryable
    assert outcome.retry_after_seconds is None
    assert len(requests) == 1
