"""Offline license signing helpers.

Supports RSA-SHA256 signatures when cryptography is available, with HMAC-SHA256
fallback helpers preserved for environments that only need shared-secret tokens.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timezone
from typing import Any

try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    from cryptography.exceptions import InvalidSignature
except Exception:  # pragma: no cover - optional runtime support
    hashes = serialization = padding = rsa = InvalidSignature = None


def generate_signing_key() -> str:
    return secrets.token_hex(32)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def sign_license(license_data: dict[str, Any], secret_key: str) -> str:
    payload = {**license_data, "iat": int(time.time())}
    payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    payload_b64 = _b64(payload_json.encode())
    sig = hmac.new(bytes.fromhex(secret_key), payload_b64.encode(), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64(sig)}"


def verify_license(token: str, secret_key: str) -> dict[str, Any] | None:
    parts = token.split(".")
    if len(parts) != 2:
        return None
    payload_b64, sig_b64 = parts
    expected = _b64(hmac.new(bytes.fromhex(secret_key), payload_b64.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig_b64, expected):
        return None
    try:
        return json.loads(_unb64(payload_b64).decode())
    except Exception:
        return None


def generate_rsa_keypair() -> dict[str, str]:
    if rsa is None or serialization is None:
        raise RuntimeError("cryptography is not available for RSA key generation")
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return {"private_key_pem": private_pem, "public_key_pem": public_pem}


def rsa_sign_license(license_data: dict[str, Any], private_key_pem: str) -> str:
    if serialization is None or padding is None or hashes is None:
        raise RuntimeError("cryptography is not available for RSA signing")
    payload = {**license_data, "iat": int(time.time()), "alg": "RS256"}
    payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    try:
        private_key = serialization.load_pem_private_key(private_key_pem.encode(), password=None)
    except (ValueError, TypeError) as exc:
        from utils.errors import ValidationError
        raise ValidationError("invalid private key PEM") from exc
    signature = private_key.sign(payload_json, padding.PKCS1v15(), hashes.SHA256())
    return f"{_b64(payload_json)}.{_b64(signature)}"


def rsa_verify_license(token: str, public_key_pem: str) -> dict[str, Any] | None:
    if serialization is None or padding is None or hashes is None:
        raise RuntimeError("cryptography is not available for RSA verification")
    parts = token.split(".")
    if len(parts) != 2:
        return None
    payload_b64, sig_b64 = parts
    payload_bytes = _unb64(payload_b64)
    signature = _unb64(sig_b64)
    public_key = serialization.load_pem_public_key(public_key_pem.encode())
    try:
        public_key.verify(signature, payload_bytes, padding.PKCS1v15(), hashes.SHA256())
        return json.loads(payload_bytes.decode())
    except (InvalidSignature, ValueError, json.JSONDecodeError, TypeError):
        return None


def is_license_expired(license_data: dict[str, Any]) -> bool:
    expires_at = license_data.get("expires_at")
    if not expires_at:
        return False
    try:
        exp_dt = datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
        # Assume UTC if the parsed datetime is naive.
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) > exp_dt
    except Exception:
        return True


def create_offline_license(license_key: str, product_id: str, user_id: str, expires_at: str, machine_fingerprint: str, secret_key: str) -> str:
    return sign_license({
        "license_key": license_key,
        "product_id": product_id,
        "user_id": user_id,
        "expires_at": expires_at,
        "machine_fingerprint": machine_fingerprint,
    }, secret_key)


def validate_offline_license(token: str, secret_key: str, machine_fingerprint: str | None = None) -> dict[str, Any]:
    data = verify_license(token, secret_key)
    if data is None:
        return {"valid": False, "error": "Invalid signature"}
    if is_license_expired(data):
        return {"valid": False, "error": "License expired", "data": data}
    if machine_fingerprint and data.get("machine_fingerprint") != machine_fingerprint:
        return {"valid": False, "error": "Machine fingerprint mismatch", "data": data}
    return {"valid": True, "data": data}
