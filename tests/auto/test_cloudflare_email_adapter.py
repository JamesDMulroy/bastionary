"""Cloudflare Email Sending adapter: payload, success and refusal handling."""
from types import SimpleNamespace

import httpx
import pytest

from services.email import cloudflare_adapter as cf
from services.email.router import registered_names

SETTINGS = SimpleNamespace(email_from="Bastionary <noreply@bastionary.com>",
                           cloudflare_account_id="acct/1", cloudflare_email_token="tok")


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body, self.content = status, body, b"x"

    def json(self):
        return self._body


def _client(calls, resp):
    class _C:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            calls.append((url, headers, json))
            if isinstance(resp, Exception):
                raise resp
            return resp
    return _C


@pytest.fixture
def adapter(monkeypatch):
    a = cf.CloudflareAdapter()
    monkeypatch.setattr(a, "_settings", lambda: SETTINGS)
    return a


def test_registered():
    assert "cloudflare" in registered_names()


async def test_send_accepted(adapter, monkeypatch):
    calls = []
    body = {"success": True, "result": {"delivered": ["a@b.c"], "permanent_bounces": [], "message_id": "m1"}}
    monkeypatch.setattr(httpx, "AsyncClient", _client(calls, _Resp(200, body)))
    r = await adapter.send(to="a@b.c", subject="s", html="<p>h</p>", text="h", reply_to="r@b.c")
    assert r.success and r.message_id == "m1" and r.provider == "cloudflare"
    url, headers, payload = calls[0]
    assert url.endswith("/accounts/acct%2F1/email/sending/send")
    assert headers["Authorization"] == "Bearer tok"
    assert payload == {"from": SETTINGS.email_from, "to": ["a@b.c"], "subject": "s",
                       "html": "<p>h</p>", "text": "h", "reply_to": "r@b.c"}


@pytest.mark.parametrize("status,body", [
    (200, {"success": True, "result": {"permanent_bounces": ["a@b.c"]}}),
    (200, {"success": True, "result": {"suppressed_recipients": ["a@b.c"]}}),
    (403, {"success": False, "errors": [{"message": "denied"}]}),
    (200, {"success": False}),
])
async def test_send_refused(adapter, monkeypatch, status, body):
    monkeypatch.setattr(httpx, "AsyncClient", _client([], _Resp(status, body)))
    r = await adapter.send(to="a@b.c", subject="s", html="h")
    assert not r.success


async def test_transport_error_hides_details(adapter, monkeypatch):
    monkeypatch.setattr(httpx, "AsyncClient", _client([], httpx.ConnectError("secret-host tok")))
    r = await adapter.send(to="a@b.c", subject="s", html="h")
    assert not r.success and r.error == "ConnectError"


def test_env_fallback_and_availability(monkeypatch):
    a = cf.CloudflareAdapter()
    monkeypatch.setattr(a, "_settings", lambda: SimpleNamespace())
    monkeypatch.delenv("BASTION_CLOUDFLARE_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("BASTION_CLOUDFLARE_EMAIL_TOKEN", raising=False)
    assert not a.is_available()
    monkeypatch.setenv("BASTION_CLOUDFLARE_ACCOUNT_ID", "acct")
    monkeypatch.setenv("BASTION_CLOUDFLARE_EMAIL_TOKEN", "tok")
    assert a.is_available()
