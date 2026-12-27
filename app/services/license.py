"""License service — create, validate, activate, revoke, list."""

import secrets
import hashlib
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from models.license import License
from models.product import Product
from utils.errors import NotFoundError, ValidationError
from services.license_machines import record_activation


def _utc_naive_now() -> datetime:
    """Return current UTC time as a naive datetime (to match DB schema)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _to_naive_utc(dt: datetime | None) -> datetime | None:
    """Normalize a datetime to naive UTC so comparisons against DB columns are safe."""
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def generate_license_key(prefix: str | None = None) -> str:
    """Generate key in format <PREFIX>-XXXX-XXXX-XXXX (uppercase alphanumeric).

    Uses `prefix` when provided (per-product branding, NXT-28); otherwise falls
    back to the global BASTION_LICENSE_KEY_PREFIX.
    """
    from config import get_settings
    if not prefix:
        prefix = get_settings().license_key_prefix
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no I/O/0/1 to avoid confusion
    groups = []
    for _ in range(3):
        group = "".join(secrets.choice(chars) for _ in range(4))
        groups.append(group)
    return f"{prefix}-" + "-".join(groups)


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


async def create_license(
    db: AsyncSession,
    app_id: str,
    user_id: str,
    tier: str = "standard",
    license_type: str = "standard",
    max_activations: int = 3,
    expires_at: datetime | None = None,
    metadata: dict | None = None,
    *,
    tenant_id: str | None = None,
    purchase_type: str = "one_time",
    payment_provider: str | None = None,
    provider_customer_id: str | None = None,
    provider_subscription_id: str | None = None,
    provider_payment_id: str | None = None,
) -> License:
    # Per-product license-key prefix (NXT-28): brand keys with the product's
    # prefix when set, else generate_license_key falls back to the global default.
    prod = (await db.execute(select(Product).where(Product.app_id == app_id))).scalar_one_or_none()
    key_prefix = prod.license_key_prefix if prod else None
    key = generate_license_key(key_prefix)
    # Ensure uniqueness with bounded retry
    unique = False
    for _ in range(10):
        existing = await db.execute(select(License).where(License.key == key))
        if not existing.scalar_one_or_none():
            unique = True
            break
        key = generate_license_key(key_prefix)
    if not unique:
        raise ValidationError("Failed to generate unique license key after 10 attempts")

    lic = License(
        user_id=user_id,
        app_id=app_id,
        key=key,
        key_hash=hash_key(key),
        tier=tier,
        status="active",
        license_type=license_type,
        max_activations=max_activations,
        activation_count=0,
        metadata_json=metadata,
        expires_at=_to_naive_utc(expires_at),
        tenant_id=tenant_id,
        purchase_type=purchase_type,
        payment_provider=payment_provider,
        provider_customer_id=provider_customer_id,
        provider_subscription_id=provider_subscription_id,
        provider_payment_id=provider_payment_id,
    )
    db.add(lic)
    await db.flush()
    await db.refresh(lic)
    return lic


async def validate_license(
    db: AsyncSession,
    key: str,
    machine_fingerprint: str | None = None,
) -> dict:
    result = await db.execute(select(License).where(License.key == key))
    lic = result.scalar_one_or_none()
    if not lic:
        return {"valid": False, "error": "License key not found"}

    if lic.status != "active":
        return {"valid": False, "error": f"License is {lic.status}", "license_id": lic.id}

    if lic.expires_at and lic.expires_at < _utc_naive_now():
        lic.status = "expired"
        await db.flush()
        return {"valid": False, "error": "License has expired", "license_id": lic.id}

    # Get product info
    prod_result = await db.execute(select(Product).where(Product.app_id == lic.app_id))
    product = prod_result.scalar_one_or_none()

    response = {
        "valid": True,
        "license_id": lic.id,
        "tier": lic.tier,
        "license_type": lic.license_type,
        "activation_count": lic.activation_count,
        "max_activations": lic.max_activations,
    }
    if product:
        response["product"] = {
            "name": product.name,
            "slug": product.slug,
            "version": product.version,
            "update_url": product.update_url,
        }
    return response


async def activate_license(
    db: AsyncSession,
    key: str,
    machine_fingerprint: str,
) -> dict:
    # Lock the license row to prevent race conditions where two concurrent
    # activation requests both pass the max_activations check.
    result = await db.execute(
        select(License).where(License.key == key).with_for_update()
    )
    lic = result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("License", key)

    if lic.status != "active":
        raise ValidationError(f"License is {lic.status}")

    if lic.expires_at and lic.expires_at < _utc_naive_now():
        lic.status = "expired"
        await db.flush()
        raise ValidationError("License has expired")

    # Check if this machine is already recorded as active in license_machines table.
    # This is the authoritative idempotency check (handles multi-machine licenses
    # correctly, unlike the legacy single machine_fingerprint column which only
    # stores the last-activated machine).
    from sqlalchemy import and_
    from models.license_machine import LicenseMachine
    existing_machine_result = await db.execute(
        select(LicenseMachine).where(
            and_(
                LicenseMachine.license_id == lic.id,
                LicenseMachine.machine_fingerprint == machine_fingerprint,
                LicenseMachine.is_active == True,
            )
        )
    )
    if existing_machine_result.scalar_one_or_none():
        # Re-activation of an already-active machine — idempotent, no count change.
        return {
            "valid": True,
            "license_id": lic.id,
            "tier": lic.tier,
            "activations_remaining": lic.max_activations - lic.activation_count,
        }

    # Also check legacy single-machine fingerprint as fallback for licenses
    # that predate the license_machines table.
    if lic.machine_fingerprint == machine_fingerprint:
        return {
            "valid": True,
            "license_id": lic.id,
            "tier": lic.tier,
            "activations_remaining": lic.max_activations - lic.activation_count,
        }

    if lic.activation_count >= lic.max_activations:
        raise ValidationError(
            f"Maximum activations reached ({lic.max_activations}). "
            "Deactivate another machine first."
        )

    lic.activation_count += 1
    lic.machine_fingerprint = machine_fingerprint
    await db.flush()
    await db.refresh(lic)

    # Record in license_machines table for per-machine tracking.
    await record_activation(db, lic.id, machine_fingerprint)

    return {
        "valid": True,
        "license_id": lic.id,
        "tier": lic.tier,
        "activations_remaining": lic.max_activations - lic.activation_count,
    }


async def deactivate_license(
    db: AsyncSession,
    key: str,
    machine_fingerprint: str,
    requester,
) -> dict:
    """Deactivate a license on a specific machine, decrementing activation_count.

    Delegates to license_machines.deactivate_machine for authoritative per-machine
    tracking. Falls back to legacy single-fingerprint deactivation for licenses that
    predate the license_machines table.
    """
    from services.license_machines import deactivate_machine as machines_deactivate

    # Prefer the per-machine table which validates fingerprint ownership.
    try:
        result = await machines_deactivate(db, key, machine_fingerprint, requester)
        return {
            "deactivated": True,
            "license_id": result["license_id"],
            "tier": None,  # not tracked in machines service result
            "activation_count": result["activations_remaining"] if "activations_remaining" in result else 0,
            "activations_remaining": result["activations_remaining"],
        }
    except ValidationError:
        # Machine not found in license_machines — fall back to legacy path for
        # licenses where machine_fingerprint is stored directly on the license row.
        pass

    # Legacy fallback: lock the license row.
    result = await db.execute(
        select(License).where(License.key == key).with_for_update()
    )
    lic = result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("License", key)
    if not getattr(requester, "is_superadmin", False) and str(getattr(lic, "user_id", "")) != str(requester.id):
        from utils.errors import ForbiddenError
        raise ForbiddenError("Cannot access another user's license")

    if lic.status != "active":
        raise ValidationError(f"License is {lic.status}")

    if lic.machine_fingerprint != machine_fingerprint:
        raise ValidationError(
            f"Machine fingerprint '{machine_fingerprint}' is not registered to this license"
        )

    if lic.activation_count <= 0:
        raise ValidationError("License has no active activations to deactivate")

    lic.activation_count -= 1
    lic.machine_fingerprint = None

    await db.flush()
    await db.refresh(lic)

    return {
        "deactivated": True,
        "license_id": lic.id,
        "tier": lic.tier,
        "activation_count": lic.activation_count,
        "activations_remaining": lic.max_activations - lic.activation_count,
    }


async def revoke_license(
    db: AsyncSession,
    key: str | None = None,
    license_id: str | None = None,
    reason: str | None = None,
) -> License:
    if key:
        result = await db.execute(select(License).where(License.key == key))
    elif license_id:
        result = await db.execute(select(License).where(License.id == license_id))
    else:
        raise ValidationError("Must provide key or license_id")

    lic = result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("License", key or license_id or "")

    lic.status = "revoked"
    lic.revoked_at = _utc_naive_now()
    if reason:
        meta = lic.metadata_json or {}
        meta["revoke_reason"] = reason
        lic.metadata_json = meta
    await db.flush()
    await db.refresh(lic)
    return lic


async def get_license(db: AsyncSession, license_id: str) -> License:
    result = await db.execute(select(License).where(License.id == license_id))
    lic = result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("License", license_id)
    return lic


async def list_licenses(
    db: AsyncSession,
    user_id: str | None = None,
    app_id: str | None = None,
    status: str | None = None,
    page: int = 1,
    per_page: int = 50,
) -> dict:
    query = select(License)
    count_query = select(func.count(License.id))

    if user_id:
        query = query.where(License.user_id == user_id)
        count_query = count_query.where(License.user_id == user_id)
    if app_id:
        query = query.where(License.app_id == app_id)
        count_query = count_query.where(License.app_id == app_id)
    if status:
        query = query.where(License.status == status)
        count_query = count_query.where(License.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.order_by(License.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    items = result.scalars().all()

    return {"items": items, "total": total, "page": page, "per_page": per_page}
