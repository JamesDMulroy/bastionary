"""Portable licence files (.lic), signed with the server's Ed25519 key.

Format: base64url(JSON payload) + "." + base64url(Ed25519 signature of the
first part). An app verifies offline with the public key alone: the EdDSA key
in /.well-known/jwks.json, whose kid the payload names. Nothing secret ships
in the app, so a copy of the app cannot mint licences. (Version 1 files were
HMAC-signed with a server secret; they are no longer accepted.)

An offline file may also name one machine ("machine") and a grace period
("grace_days"): it keeps working that many days past expires_at, so an
air-gapped install survives renewal lag. Both are inside the signature.
"""

import base64
import hashlib
import json
from datetime import datetime, timedelta, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.serialization import load_pem_private_key, load_pem_public_key

from services.jwt_keys import get_ed25519_keys

VERSION = 2
MAX_GRACE_DAYS = 90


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
    machine: str | None = None,
    grace_days: int = 0,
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
    if machine:
        payload["machine"] = machine
    if grace_days:
        payload["grace_days"] = max(0, min(MAX_GRACE_DAYS, int(grace_days)))
    payload_b64 = _b64(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    signature = load_pem_private_key(private_pem, password=None).sign(payload_b64.encode())
    return f"{payload_b64}.{_b64(signature)}"


def verify_license_file(lic_content: str, machine: str | None = None) -> tuple[bool, dict | None]:
    """Check a .lic file's signature, machine and expiry. Returns (valid, payload).

    A file bound to a machine is refused for any other machine named here.
    Past expires_at but inside its grace period, it is valid with
    payload["in_grace"] True and payload["grace_until"] set.
    """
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
    if machine is not None and payload.get("machine") not in (None, machine):
        return False, {"error": "wrong_machine", **payload}
    if payload.get("expires_at"):
        try:
            exp = datetime.fromisoformat(payload["expires_at"])
            grace = max(0, min(MAX_GRACE_DAYS, int(payload.get("grace_days") or 0)))
        except (TypeError, ValueError):
            return False, None
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        until = exp + timedelta(days=grace)
        if now > until:
            return False, {"error": "license_expired", **payload}
        if now > exp:
            return True, {**payload, "in_grace": True, "grace_until": until.isoformat()}
    return True, payload
