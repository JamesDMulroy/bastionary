"""Licence files are Ed25519-signed and verify with the published public key alone."""
import base64
import hashlib
import hmac
import json

import pytest
from cryptography.hazmat.primitives.serialization import load_pem_public_key

from config import get_settings
from services import jwt_keys, license_file


@pytest.fixture(autouse=True)
def ed_key(tmp_path, monkeypatch):
    monkeypatch.setattr(jwt_keys, "_ED25519_KEY_PATH", tmp_path / "ed25519.pem")
    jwt_keys.get_ed25519_keys.cache_clear()
    yield
    jwt_keys.get_ed25519_keys.cache_clear()


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def test_round_trip_and_offline_check_with_jwks_key():
    content = license_file.generate_license_file("KEY-1", "a@example.com", "widget", expires_at="2999-01-01T00:00:00")
    ok, payload = license_file.verify_license_file(content)
    assert ok and payload["key"] == "KEY-1" and payload["alg"] == "EdDSA"
    jwk = next(k for k in jwt_keys.get_jwks_document()["keys"] if k.get("crv") == "Ed25519")
    assert payload["kid"] == jwk["kid"]
    # An app needs only the public key: no shared secret.
    body, sig = content.split(".")
    load_pem_public_key(jwt_keys.get_ed25519_keys()[1]).verify(_unb64(sig), body.encode())


def test_tampered_payload_and_forged_hmac_are_rejected():
    content = license_file.generate_license_file("KEY-1", "a@example.com", "widget")
    body, sig = content.split(".")
    payload = json.loads(_unb64(body))
    payload["tier"] = "enterprise"
    forged = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    assert license_file.verify_license_file(f"{forged}.{sig}") == (False, None)
    # The old v1 format, HMAC-signed with the server secret, no longer verifies.
    v1 = base64.urlsafe_b64encode(json.dumps({"v": 1, "key": "K"}).encode()).decode()
    mac = hmac.new(get_settings().jwt_secret.encode(), v1.encode(), hashlib.sha256).hexdigest()
    assert license_file.verify_license_file(f"{v1}.{mac}") == (False, None)
    assert license_file.verify_license_file("junk") == (False, None)


def test_expired_file_is_reported():
    content = license_file.generate_license_file("KEY-2", "a@example.com", "widget", expires_at="2000-01-01T00:00:00")
    ok, payload = license_file.verify_license_file(content)
    assert not ok and payload["error"] == "license_expired"

def test_file_naming_another_key_is_rejected():
    """A file whose kid is not the server's current key fails, even when the
    signature checks out, so a rotated-out key's files cannot pass as current."""
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    content = license_file.generate_license_file("KEY-1", "a@example.com", "widget")
    payload = json.loads(_unb64(content.split(".")[0]))
    payload["kid"] = "00000000"
    body = base64.urlsafe_b64encode(json.dumps(payload, sort_keys=True).encode()).decode().rstrip("=")
    private_pem = jwt_keys.get_ed25519_keys()[0]
    sig = base64.urlsafe_b64encode(load_pem_private_key(private_pem, password=None).sign(body.encode())).decode().rstrip("=")
    assert license_file.verify_license_file(f"{body}.{sig}") == (False, None)


def test_jwks_publishes_licence_key_before_any_licence_is_issued():
    # A fresh server must already publish the key apps use to check .lic files offline.
    assert not jwt_keys._ED25519_KEY_PATH.exists()
    keys = jwt_keys.get_jwks_document()["keys"]
    assert any(k.get("crv") == "Ed25519" for k in keys)
