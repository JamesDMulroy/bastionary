"""License file (.lic) generation — HMAC-signed portable license files."""

import hashlib
import hmac
import json
import base64
from datetime import datetime, timezone

from config import get_settings


def generate_license_file(
    license_key: str,
    user_email: str,
    product_slug: str,
    tier: str = "standard",
    max_activations: int = 3,
    expires_at: str | None = None,
    metadata: dict | None = None,
) -> str:
    """Generate a signed .lic file content string.

    Format: base64(JSON payload) + "." + HMAC-SHA256 signature
    Desktop apps can verify offline by checking the HMAC with a shared secret.
    """
    payload = {
        "v": 1,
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

    payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()

    secret = get_settings().jwt_secret.encode()
    signature = hmac.new(secret, payload_b64.encode(), hashlib.sha256).hexdigest()

    return f"{payload_b64}.{signature}"


def verify_license_file(lic_content: str) -> tuple[bool, dict | None]:
    """Verify a .lic file's signature. Returns (valid, payload)."""
    try:
        parts = lic_content.strip().split(".")
        if len(parts) != 2:
            return False, None

        payload_b64, signature = parts
        secret = get_settings().jwt_secret.encode()
        expected_sig = hmac.new(secret, payload_b64.encode(), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(signature, expected_sig):
            return False, None

        payload_json = base64.urlsafe_b64decode(payload_b64).decode()
        payload = json.loads(payload_json)

        # Check expiry
        if payload.get("expires_at"):
            exp = datetime.fromisoformat(payload["expires_at"])
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > exp:
                return False, {"error": "license_expired", **payload}

        return True, payload
    except Exception:
        return False, None
