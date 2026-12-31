"""LIKE patterns, SMS MFA challenges and passkey attestation parsing reject
input that would otherwise change what the server does."""
import asyncio
import hashlib
import struct
import types

import pytest
from services import webauthn_service as wa
from services.sms_mfa import check_sms_mfa
from utils.errors import AuthError
from utils.sql_like import LIKE_ESCAPE, escape_like

# ── LIKE escaping ────────────────────────────────────────────────────────────

def test_escape_like_neutralises_wildcards():
    assert escape_like("50%_off") == r"50\%\_off"
    assert escape_like("a\\b") == "a\\\\b"
    assert escape_like("plain") == "plain"
    assert LIKE_ESCAPE == "\\"


def test_escaped_pattern_matches_only_literal_text():
    import sqlite3
    con = sqlite3.connect(":memory:")
    con.execute("create table t (v text)")
    con.executemany("insert into t values (?)", [("a%b",), ("axxb",), ("a_b",), ("acb",)])
    rows = lambda q: sorted(r[0] for r in con.execute(
        "select v from t where v like ? escape ?", (f"%{escape_like(q)}%", LIKE_ESCAPE)))
    assert rows("a%b") == ["a%b"]
    assert rows("a_b") == ["a_b"]


# ── SMS MFA challenge ────────────────────────────────────────────────────────

def _user(**kw):
    base = {"phone_verified": True, "phone_number": "+15551234567",
            "metadata_json": {"sms_mfa": {"enrolled": True}}}
    base.update(kw)
    return types.SimpleNamespace(**base)


def test_sms_mfa_challenge_masks_the_phone():
    out = asyncio.run(check_sms_mfa(_user(), None))
    assert out == {"mfa_required": True, "mfa_method": "sms", "phone_masked": "********4567"}


@pytest.mark.parametrize("user,code", [
    (_user(), "123456"),                              # code already supplied
    (_user(phone_verified=False), None),              # phone not verified
    (_user(metadata_json={}), None),                  # not enrolled
    (_user(metadata_json=None), None),
])
def test_sms_mfa_no_challenge(user, code):
    assert asyncio.run(check_sms_mfa(user, code)) is None


# ── Passkey attestationObject ────────────────────────────────────────────────

def _cbor_head(major, n):
    if n < 24:
        return bytes([major << 5 | n])
    if n < 256:
        return bytes([major << 5 | 24, n])
    return bytes([major << 5 | 25]) + struct.pack(">H", n)


def _cbor(v):
    if isinstance(v, bytes):
        return _cbor_head(2, len(v)) + v
    if isinstance(v, str):
        b = v.encode()
        return _cbor_head(3, len(b)) + b
    if isinstance(v, list):
        return _cbor_head(4, len(v)) + b"".join(_cbor(x) for x in v)
    if isinstance(v, dict):
        return _cbor_head(5, len(v)) + b"".join(_cbor(k) + _cbor(x) for k, x in v.items())
    raise TypeError(v)


RP = "id.example.com"
RP_HASH = hashlib.sha256(RP.encode()).digest()
AUTH_DATA = RP_HASH + b"\x41" + struct.pack(">I", 7) + b"\x00" * 16


def test_attestation_auth_data_is_taken_from_the_map():
    obj = _cbor({"fmt": "none", "attStmt": {}, "authData": AUTH_DATA})
    assert wa._auth_data_from_attestation(obj, RP) == AUTH_DATA


def test_rp_hash_planted_in_att_stmt_is_not_used():
    # An attacker puts the real rpIdHash inside attStmt and a foreign one in authData.
    forged = hashlib.sha256(b"evil.example").digest() + AUTH_DATA[32:]
    obj = _cbor({"fmt": "packed", "attStmt": {"x5c": [RP_HASH + b"\x45" + b"\x00" * 60]},
                 "authData": forged})
    with pytest.raises(AuthError, match="different relying party"):
        wa._auth_data_from_attestation(obj, RP)


@pytest.mark.parametrize("blob", [
    b"",
    b"\xff\xff",
    RP_HASH + AUTH_DATA,                                         # raw bytes, not CBOR
    _cbor({"fmt": "none", "attStmt": {}}),                       # no authData
    _cbor({"fmt": "none", "attStmt": {}, "authData": b"\x00" * 10}),  # too short
    _cbor({"fmt": "none", "attStmt": {}, "authData": AUTH_DATA}) + b"\x00",  # trailing bytes
])
def test_malformed_attestation_is_rejected(blob):
    with pytest.raises(AuthError):
        wa._auth_data_from_attestation(blob, RP)
