"""Resend webhooks are accepted only with a fresh Svix signature made with the
configured secret."""
import base64
import hashlib
import hmac

import pytest
from routers import resend_webhook as rw

from config import get_settings

KEY = b"0123456789abcdef0123456789abcdef"
SECRET = "whsec_" + base64.b64encode(KEY).decode()
NOW = 1_767_139_200
BODY = b'{"type":"email.delivered","data":{}}'


def _sign(msg_id, ts, body, key=KEY):
    mac = hmac.new(key, f"{msg_id}.{ts}.".encode() + body, hashlib.sha256).digest()
    return "v1," + base64.b64encode(mac).decode()


@pytest.fixture(autouse=True)
def _secret(monkeypatch):
    monkeypatch.setattr(get_settings(), "resend_webhook_secret", SECRET)


def test_valid_signature_is_accepted():
    sig = _sign("msg_1", NOW, BODY)
    assert rw._verify_signature(BODY, "msg_1", str(NOW), "v1,bm9wZQ== " + sig, now=NOW)


@pytest.mark.parametrize("msg_id,ts,body,sig", [
    ("msg_1", NOW, BODY + b" ", _sign("msg_1", NOW, BODY)),           # body changed
    ("msg_2", NOW, BODY, _sign("msg_1", NOW, BODY)),                  # id changed
    ("msg_1", NOW, BODY, _sign("msg_1", NOW, BODY, key=b"other")),    # wrong key
    ("msg_1", NOW, BODY, _sign("msg_1", NOW, BODY).replace("v1,", "v2,")),
    ("msg_1", NOW, BODY, hmac.new(KEY, BODY, hashlib.sha256).hexdigest()),  # old bare-hex form
])
def test_bad_signature_is_refused(msg_id, ts, body, sig):
    assert not rw._verify_signature(body, msg_id, str(ts), sig, now=NOW)


def test_stale_or_future_timestamp_is_refused():
    for ts in (NOW - 301, NOW + 301):
        assert not rw._verify_signature(BODY, "m", str(ts), _sign("m", ts, BODY), now=NOW)


def test_missing_headers_or_secret_are_refused(monkeypatch):
    sig = _sign("m", NOW, BODY)
    assert not rw._verify_signature(BODY, None, str(NOW), sig, now=NOW)
    assert not rw._verify_signature(BODY, "m", "not-a-number", sig, now=NOW)
    monkeypatch.setattr(get_settings(), "resend_webhook_secret", "")
    assert not rw._verify_signature(BODY, "m", str(NOW), sig, now=NOW)
