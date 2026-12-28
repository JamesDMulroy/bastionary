"""Offline app licence tokens: LICENSE.ACTIVATE_APP and LICENSE.MY_MACHINES.

A token is b64url(payload JSON).b64url(Ed25519 signature over those bytes).
The app checks it offline with the public key it ships with. The private key
lives in a file named by the product's app_token_signing_key_file setting,
holding either a raw 32-byte seed in base64 or a PEM private key.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import time
from datetime import UTC, datetime

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from models.license import License
from models.license_machine import LicenseMachine
from models.product import Product
from services.license import activate_license
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import NotFoundError, ValidationError

from sales import SalesError, product_config


def load_signing_key(path: str) -> Ed25519PrivateKey:
    try:
        with open(path, "rb") as fh:
            raw = fh.read().strip()
    except (OSError, TypeError):
        raise SalesError("APP_LICENSE_UNAVAILABLE", "App licence signing is not configured", 503)
    try:
        if raw.startswith(b"-----BEGIN"):
            key = serialization.load_pem_private_key(raw, password=None)
        else:
            key = Ed25519PrivateKey.from_private_bytes(base64.b64decode(raw, validate=True))
    except (ValueError, TypeError, binascii.Error):
        raise SalesError("APP_LICENSE_UNAVAILABLE", "App licence signing key is invalid", 503)
    if not isinstance(key, Ed25519PrivateKey):
        raise SalesError("APP_LICENSE_UNAVAILABLE", "App licence signing key must be Ed25519", 503)
    return key


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def token_tier(cfg: dict, licence_tier: str | None) -> str:
    tiers = cfg.get("token_tiers") or []
    tier = (licence_tier or "").lower()
    return tier if isinstance(tiers, list) and tier in tiers else str(cfg.get("default_token_tier", "pro"))


def sign_token(key: Ed25519PrivateKey, payload: dict) -> str:
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return f"{_b64url(body)}.{_b64url(key.sign(body))}"


async def _licence_for(db: AsyncSession, license_key: str, slug: str) -> License:
    lic = (await db.execute(select(License).where(License.key == license_key))).scalar_one_or_none()
    if lic is None:
        raise NotFoundError("License", "not-found")
    product = (await db.execute(
        select(Product).where(Product.app_id == lic.app_id, Product.slug == slug).limit(1)
    )).scalar_one_or_none()
    if product is None:
        raise ValidationError("This licence is not for this product")
    return lic


async def activate_app(db: AsyncSession, *, license_key: str, product_slug: str,
                       machine_fingerprint: str) -> dict:
    cfg = product_config(product_slug)
    key_file = cfg.get("app_token_signing_key_file")
    if not key_file:
        raise SalesError("APP_LICENSE_UNAVAILABLE", "This product has no app licence tokens", 404)
    lic = await _licence_for(db, license_key, product_slug)
    key = load_signing_key(key_file)  # before activating, so a bad key uses no device slot
    try:
        activation = await activate_license(db, license_key, machine_fingerprint)
    except ValidationError as exc:
        if "Maximum activations reached" in str(exc):
            raise SalesError("DEVICE_LIMIT", "This licence is already active on the maximum number of "
                             "devices. Remove one with LICENSE.MY_MACHINES and LICENSE.DEACTIVATE, then try again.", 403)
        raise
    tier = token_tier(cfg, lic.tier)
    expiry = lic.expires_at
    payload = {
        "product": product_slug,
        "tier": tier,
        "expiry": int(expiry.replace(tzinfo=UTC).timestamp()) if expiry else None,
        "issued_to_hash": hashlib.sha256(machine_fingerprint.encode("utf-8")).hexdigest(),
        "issued_at": int(time.time()),
        "license_id": str(lic.id),
    }
    return {"token": sign_token(key, payload), "tier": tier,
            "activations_remaining": activation["activations_remaining"]}


async def my_machines(db: AsyncSession, *, license_key: str) -> dict:
    """The key holder's own active devices. The secret key proves ownership."""
    now = datetime.now(UTC).replace(tzinfo=None)
    lic = (await db.execute(select(License).where(
        License.key == license_key, License.status == "active", License.revoked_at.is_(None),
        (License.expires_at.is_(None) | (License.expires_at > now)),
    ))).scalar_one_or_none()
    if lic is None:
        raise NotFoundError("License", "not-found")
    machines = (await db.execute(
        select(LicenseMachine).where(LicenseMachine.license_id == lic.id, LicenseMachine.is_active.is_(True))
        .order_by(LicenseMachine.activated_at.desc())
    )).scalars().all()
    return {
        "max_activations": lic.max_activations,
        "activation_count": lic.activation_count,
        "machines": [{
            "machine_id": m.machine_fingerprint,
            "name": m.label,
            "platform": None,
            "activated_at": m.activated_at.isoformat() if m.activated_at else None,
            "last_seen_at": None,
        } for m in machines],
    }
