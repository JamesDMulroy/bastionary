"""Floating license service — concurrent seat management.

A floating (concurrent-use) license allows up to `concurrent_limit` machines
to be active simultaneously, from a pool of `seat_count` total seats.

Checkout: machine claims a seat slot (up to concurrent_limit).
Release: machine frees its slot.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.license import License
from models.license_machine import LicenseMachine
from utils.errors import NotFoundError, ValidationError

logger = logging.getLogger("bastion.floating_license")

FLOATING_PURCHASE_TYPE = "floating"


async def create_floating_license(
    db: AsyncSession,
    user_id: str,
    app_id: str,
    seat_count: int,
    concurrent_limit: int,
    tier: str = "standard",
    expires_at: datetime | None = None,
) -> License:
    """Create a floating license with seat_count total seats and concurrent_limit max concurrent.

    concurrent_limit <= seat_count.
    """
    if concurrent_limit > seat_count:
        raise ValidationError(
            f"concurrent_limit ({concurrent_limit}) cannot exceed seat_count ({seat_count})"
        )

    from services.license import generate_license_key, hash_key
    key = generate_license_key()

    meta = {
        "seat_count": seat_count,
        "concurrent_limit": concurrent_limit,
    }
    lic = License(
        user_id=user_id,
        app_id=app_id,
        key=key,
        key_hash=hash_key(key),
        tier=tier,
        status="active",
        purchase_type=FLOATING_PURCHASE_TYPE,
        max_activations=concurrent_limit,  # reuse field for concurrent cap
        activation_count=0,
        metadata_json=meta,
        expires_at=expires_at,
    )
    db.add(lic)
    await db.flush()

    logger.info(
        "floating_license_created id=%s seats=%d concurrent=%d",
        lic.id, seat_count, concurrent_limit,
    )
    return lic


async def checkout_seat(
    db: AsyncSession,
    license_key: str,
    machine_fingerprint: str,
    label: str | None = None,
) -> dict:
    """Check out a floating seat for a machine.

    Enforces concurrent_limit. If the machine already holds a seat, returns
    the existing record (idempotent).
    """
    lic_result = await db.execute(
        select(License).where(
            License.key == license_key,
            License.purchase_type == FLOATING_PURCHASE_TYPE,
            License.status == "active",
        ).with_for_update()
    )
    lic = lic_result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("FloatingLicense", license_key)

    meta = lic.metadata_json or {}
    concurrent_limit = meta.get("concurrent_limit", lic.max_activations)

    # Check if machine already holds a seat
    existing_result = await db.execute(
        select(LicenseMachine).where(
            and_(
                LicenseMachine.license_id == lic.id,
                LicenseMachine.machine_fingerprint == machine_fingerprint,
                LicenseMachine.is_active == True,
            )
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing:
        return {
            "license_id": lic.id,
            "machine_fingerprint": machine_fingerprint,
            "seats_active": lic.activation_count,
            "concurrent_limit": concurrent_limit,
            "already_checked_out": True,
        }

    # Count currently active seats
    active_count_result = await db.execute(
        select(func.count(LicenseMachine.id)).where(
            and_(
                LicenseMachine.license_id == lic.id,
                LicenseMachine.is_active == True,
            )
        )
    )
    active_count = active_count_result.scalar() or 0

    if active_count >= concurrent_limit:
        raise ValidationError(
            f"Concurrent seat limit reached ({concurrent_limit}/{concurrent_limit}). "
            "Another machine must release its seat first."
        )

    machine = LicenseMachine(
        license_id=lic.id,
        machine_fingerprint=machine_fingerprint,
        label=label,
        is_active=True,
    )
    db.add(machine)
    lic.activation_count = active_count + 1
    await db.flush()

    logger.info(
        "floating_seat_checkout license=%s fp=%s active=%d/%d",
        lic.id, machine_fingerprint, active_count + 1, concurrent_limit,
    )
    return {
        "license_id": lic.id,
        "machine_fingerprint": machine_fingerprint,
        "seats_active": active_count + 1,
        "concurrent_limit": concurrent_limit,
        "already_checked_out": False,
    }


async def release_seat(
    db: AsyncSession,
    license_key: str,
    machine_fingerprint: str,
) -> dict:
    """Release a floating seat — frees the slot for another machine."""
    lic_result = await db.execute(
        select(License).where(
            License.key == license_key,
            License.purchase_type == FLOATING_PURCHASE_TYPE,
        )
    )
    lic = lic_result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("FloatingLicense", license_key)

    machine_result = await db.execute(
        select(LicenseMachine).where(
            and_(
                LicenseMachine.license_id == lic.id,
                LicenseMachine.machine_fingerprint == machine_fingerprint,
                LicenseMachine.is_active == True,
            )
        )
    )
    machine = machine_result.scalar_one_or_none()
    if not machine:
        raise ValidationError(
            f"Machine '{machine_fingerprint}' does not hold an active seat on this license"
        )

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    machine.is_active = False
    machine.deactivated_at = now
    if lic.activation_count > 0:
        lic.activation_count -= 1
    await db.flush()

    meta = lic.metadata_json or {}
    concurrent_limit = meta.get("concurrent_limit", lic.max_activations)

    logger.info(
        "floating_seat_released license=%s fp=%s remaining_active=%d",
        lic.id, machine_fingerprint, lic.activation_count,
    )
    return {
        "license_id": lic.id,
        "machine_fingerprint": machine_fingerprint,
        "released_at": now.isoformat(),
        "seats_active": lic.activation_count,
        "concurrent_limit": concurrent_limit,
        "seats_available": concurrent_limit - lic.activation_count,
    }


async def list_active_seats(db: AsyncSession, license_id: str) -> dict:
    """List currently active concurrent seat holders for a floating license."""
    lic_result = await db.execute(
        select(License).where(
            License.id == license_id,
            License.purchase_type == FLOATING_PURCHASE_TYPE,
        )
    )
    lic = lic_result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("FloatingLicense", license_id)

    result = await db.execute(
        select(LicenseMachine).where(
            and_(
                LicenseMachine.license_id == lic.id,
                LicenseMachine.is_active == True,
            )
        ).order_by(LicenseMachine.activated_at)
    )
    seats = result.scalars().all()
    meta = lic.metadata_json or {}
    concurrent_limit = meta.get("concurrent_limit", lic.max_activations)
    seat_count = meta.get("seat_count", lic.max_activations)

    return {
        "license_id": license_id,
        "seat_count": seat_count,
        "concurrent_limit": concurrent_limit,
        "seats_active": len(seats),
        "seats_available": concurrent_limit - len(seats),
        "machines": [
            {
                "id": m.id,
                "machine_fingerprint": m.machine_fingerprint,
                "label": m.label,
                "checked_out_at": m.activated_at.isoformat() if m.activated_at else None,
            }
            for m in seats
        ],
    }
