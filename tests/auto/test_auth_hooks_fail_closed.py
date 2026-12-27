"""A pre-auth hook that cannot give a decision denies, unless the operator opts in."""
import types

import httpx
import pytest

import utils.ssrf
from config import get_settings
from services import auth_hooks


def _hook():
    return types.SimpleNamespace(
        id="h1", name="gate", trigger="pre_login", url="https://hooks.example/x",
        secret=None, timeout_ms=1000,
    )


def _client(respond):
    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def post(self, url, content=None, headers=None):
            return respond()

    return lambda *a, **k: Client()


def _resp(status, payload=None, text=None):
    req = httpx.Request("POST", "https://hooks.example/x")
    if payload is not None:
        return httpx.Response(status, json=payload, request=req)
    return httpx.Response(status, text=text or "", request=req)


@pytest.fixture
def fail_open(monkeypatch):
    def set_(value):
        monkeypatch.setattr(get_settings(), "auth_hooks_fail_open", value, raising=False)
    set_(False)
    return set_


def _boom():
    raise httpx.ConnectError("refused")


@pytest.mark.parametrize("respond, expected", [
    (_boom, False),
    (lambda: _resp(503, text="down"), False),
    (lambda: _resp(500, {"allow": True}), False),
    (lambda: _resp(200, {}), True),
    (lambda: _resp(200, {"allow": True}), True),
    (lambda: _resp(200, {"allow": False, "reason": "no"}), False),
    (lambda: _resp(200, ["not", "a", "dict"]), True),
    (lambda: _resp(200, text="not json"), True),
])
async def test_decision_fails_closed(monkeypatch, fail_open, respond, expected):
    monkeypatch.setattr(utils.ssrf, "pinned_async_client", _client(respond))
    result = await auth_hooks._call_hook(_hook(), {"event": {}})
    assert result["allow"] is expected


@pytest.mark.parametrize("respond", [_boom, lambda: _resp(502, text="bad gateway")])
async def test_fail_open_setting_lets_unreachable_hook_through(monkeypatch, fail_open, respond):
    fail_open(True)
    monkeypatch.setattr(utils.ssrf, "pinned_async_client", _client(respond))
    result = await auth_hooks._call_hook(_hook(), {"event": {}})
    assert result["allow"] is True


async def test_explicit_deny_still_denies_with_fail_open(monkeypatch, fail_open):
    fail_open(True)
    monkeypatch.setattr(utils.ssrf, "pinned_async_client",
                        _client(lambda: _resp(200, {"allow": False, "reason": "blocked"})))
    result = await auth_hooks._call_hook(_hook(), {"event": {}})
    assert result["allow"] is False
    assert result["reason"] == "blocked"


def test_default_is_fail_closed():
    assert get_settings().__class__.model_fields["auth_hooks_fail_open"].default is False
