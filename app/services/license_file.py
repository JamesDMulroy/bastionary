"""Portable licence files (.lic), signed with the server's Ed25519 key.

Format: base64url(JSON payload) + "." + base64url(Ed25519 signature of the
first part). An app verifies offline with the public key alone: the EdDSA key
in /.well-known/jwks.json, whose kid the payload names. Nothing secret ships
in the app, so a copy of the app cannot mint licences. (Version 1 files were
HMAC-signed with a server secret; they are no longer accepted.)
"""

import base64
import hashlib
import json
from datetime import datetime, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.serialization import load_pem_private_key, load_pem_public_key

from services.jwt_keys import get_ed25519_keys

VERSION = 2


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _kid(public_pem: bytes) -> str:
    return hashlib.sha256(public_pem).hexdigest()[:8]  # same kid as the JWKS entry


def generate_license_file(
    license_key: str,
    user_email: str,
    product_slug: str,
    tier: str = "standard",
    max_activations: int = 3,
    expires_at: str | None = None,
    metadata: dict | None = None,
) -> str:
    """The signed .lic content for one licence."""
    private_pem, public_pem = get_ed25519_keys()
    payload = {
        "v": VERSION,
        "alg": "EdDSA",
        "kid": _kid(public_pem),
        "key": license_key,
        "email": user_email,
        "product": product_slug,
        "tier": tier,
        "max_activations": max_activations,
        "issued_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
    }
    if expires_at:
        payload["expires_at"] = expires_at
    if metadata:
        payload["meta"] = metadata
    payload_b64 = _b64(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    signature = load_pem_private_key(private_pem, password=None).sign(payload_b64.encode())
    return f"{payload_b64}.{_b64(signature)}"


def verify_license_file(lic_content: str) -> tuple[bool, dict | None]:
    """Check a .lic file's signature and expiry. Returns (valid, payload)."""
    try:
        payload_b64, signature = lic_content.strip().split(".")
        _, public_pem = get_ed25519_keys()
        load_pem_public_key(public_pem).verify(_unb64(signature), payload_b64.encode())
        payload = json.loads(_unb64(payload_b64))
    except (ValueError, InvalidSignature, TypeError):
        return False, None
    if (not isinstance(payload, dict) or payload.get("v") != VERSION
            or payload.get("kid") != _kid(public_pem)):
        return False, None
    if payload.get("expires_at"):
        try:
            exp = datetime.fromisoformat(payload["expires_at"])
        except (TypeError, ValueError):
            return False, None
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > exp:
            return False, {"error": "license_expired", **payload}
    return True, payload
