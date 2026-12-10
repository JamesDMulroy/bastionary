"""Offline license service — generate and verify cryptographically-signed licenses.

Uses RSA-PSS SHA-256 to sign a JSON payload containing license metadata.
Private keys are kept server-side; only public keys are distributed with
the client application.

Typical workflow:
    1. Server generates a key-pair once (or loads one from config).
    2. ``generate_offline_license()`` signs the license data and returns a bundle.
    3. Client calls ``verify_offline_license()`` with the server's public key
       to confirm authenticity and extract the license terms.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

logger = logging.getLogger("bastion.offline_license")


def generate_keypair(key_size: int = 2048) -> rsa.RSAPrivateKey:
    """Generate a new RSA key-pair for offline license signing."""
    return rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
        backend=default_backend(),
    )


def export_public_key_pem(private_key: rsa.RSAPrivateKey) -> str:
    """Export the public key in PEM format (for distribution with the client)."""
    return private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()


def import_public_key_pem(pem: str) -> rsa.RSAPublicKey:
    """Load a public key from a PEM string."""
    return serialization.load_pem_public_key(pem.encode(), backend=default_backend())


def generate_offline_license(
    license_key: str,
    product_id: str,
    expiry: str,
    features: list[str],
    private_key: rsa.RSAPrivateKey,
    extra: dict | None = None,
) -> dict:
    """Sign a license bundle with *private_key*.

    Args:
        license_key: Unique license identifier.
        product_id: Product this license is for.
        expiry: ISO-8601 date string (e.g. ``"2026-12-31"``).
        features: List of feature flags included in this license.
        private_key: RSA private key for signing.
        extra: Optional extra metadata to embed in the license.

    Returns:
        Dict with ``license_data`` (JSON string) and ``signature`` (hex string).
    """
    license_data = {
        "license_key": license_key,
        "product_id": product_id,
        "expiry": expiry,
        "features": features,
        "issued_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
    }
    if extra:
        license_data.update(extra)

    license_json = json.dumps(license_data, sort_keys=True, separators=(",", ":"))

    signature = private_key.sign(
        license_json.encode(),
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH,
        ),
        hashes.SHA256(),
    )

    logger.info("offline_license_generated license_key=%s product=%s", license_key, product_id)

    return {
        "license_data": license_json,
        "signature": signature.hex(),
    }


def verify_offline_license(
    bundle: dict,
    public_key: rsa.RSAPublicKey,
) -> bool:
    """Verify the RSA-PSS signature on *bundle*.

    Args:
        bundle: Dict with ``license_data`` (JSON string) and ``signature`` (hex).
        public_key: RSA public key matching the signing key.

    Returns:
        True if the signature is valid, False otherwise.
    """
    try:
        license_json: str = bundle["license_data"]
        signature = bytes.fromhex(bundle["signature"])

        public_key.verify(
            signature,
            license_json.encode(),
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )
        return True
    except (KeyError, ValueError, TypeError) as exc:
        logger.warning("offline_license_verify_error: %s", exc)
        return False
    except Exception:
        # Cryptographic failure
        return False


def get_license_info(bundle: dict) -> dict:
    """Parse and return the license data from *bundle*.

    Does NOT verify the signature — call ``verify_offline_license`` first.
    """
    return json.loads(bundle["license_data"])


def is_license_expired(bundle: dict) -> bool:
    """Return True if the ``expiry`` field in *bundle* is in the past."""
    info = get_license_info(bundle)
    expiry_str = info.get("expiry", "")
    if not expiry_str:
        return True
    try:
        expiry = datetime.fromisoformat(expiry_str).replace(tzinfo=timezone.utc)
        return expiry < datetime.now(timezone.utc)
    except ValueError:
        logger.warning("offline_license_invalid_expiry: %s", expiry_str)
        return True
