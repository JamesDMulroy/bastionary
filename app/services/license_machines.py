"""License machine tracking — per-machine activation records.

Provides LIST_MACHINES and DEACTIVATE_MACHINE operations with proper
concurrency safety via row-level DB queries.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from models.license import License
from models.license_machine import LicenseMachine
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import ForbiddenError, NotFoundError, ValidationError

logger = logging.getLogger("bastion.license_machines")


def ensure_can_manage(lic: License, requester) -> None:
    """Refuse a signed-in user who is neither the licence owner nor a superadmin.

    requester is None for app calls made without a login (LICENSE.DEACTIVATE):
    there, holding the licence key is the proof, as for LICENSE.ACTIVATE_APP.
    """
    if requester is None or getattr(requester, "is_superadmin", False):
        return
    if str(getattr(lic, "user_id", "")) != str(getattr(requester, "id", "")):
        raise ForbiddenError("Cannot access another user's license")


async def list_machines(db: AsyncSession, license_key: str, requester) -> list[dict]:
    """Return all machines (active and deactivated) for a license."""
    lic_result = await db.execute(
        select(License).where(License.key == license_key)
    )
    lic = lic_result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("License", license_key)
    ensure_can_manage(lic, requester)

    result = await db.execute(
        select(LicenseMachine)
        .where(LicenseMachine.license_id == lic.id)
        .order_by(LicenseMachine.activated_at.desc())
    )
    machines = result.scalars().all()

    return [
        {
            "id": m.id,
            "license_id": m.license_id,
            "machine_fingerprint": m.machine_fingerprint,
            "label": m.label,
            "is_active": m.is_active,
            "activated_at": m.activated_at.isoformat() if m.activated_at else None,
            "deactivated_at": m.deactivated_at.isoformat() if m.deactivated_at else None,
        }
        for m in machines
    ]


async def record_activation(
    db: AsyncSession,
    license_id: str,
    machine_fingerprint: str,
    label: str | None = None,
) -> LicenseMachine:
    """Record a machine activation in the license_machines table.

    Called from license.activate_license() after successful activation.
    Idempotent: if the machine is already active for this license, returns
    the existing record.
    """
    existing_result = await db.execute(
        select(LicenseMachine).where(
            and_(
                LicenseMachine.license_id == license_id,
                LicenseMachine.machine_fingerprint == machine_fingerprint,
                LicenseMachine.is_active == True,
            )
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing:
        return existing

    machine = LicenseMachine(
        license_id=license_id,
        machine_fingerprint=machine_fingerprint,
        label=label,
        is_active=True,
    )
    db.add(machine)
    await db.flush()
    logger.info("license_machine_activated license=%s fp=%s", license_id, machine_fingerprint)
    return machine


async def deactivate_machine(
    db: AsyncSession,
    license_key: str,
    machine_fingerprint: str,
    requester,
) -> dict:
    """Deactivate a specific machine fingerprint from a license.

    Per-machine deactivation (unlike global license deactivation).
    Decrements License.activation_count.
    """
    lic_result = await db.execute(
        select(License).where(License.key == license_key).with_for_update()
    )
    lic = lic_result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("License", license_key)
    ensure_can_manage(lic, requester)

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
            f"Machine fingerprint '{machine_fingerprint}' is not an active activation for this license"
        )

    now = datetime.now(UTC).replace(tzinfo=None)
    machine.is_active = False
    machine.deactivated_at = now

    # Decrement activation count on the license
    if lic.activation_count > 0:
        lic.activation_count -= 1

    # Clear the legacy single-machine fingerprint if it matches
    if lic.machine_fingerprint == machine_fingerprint:
        lic.machine_fingerprint = None

    await db.flush()
    logger.info(
        "license_machine_deactivated license=%s fp=%s remaining=%d",
        lic.id, machine_fingerprint, lic.max_activations - lic.activation_count,
    )

    return {
        "license_id": lic.id,
        "license_key": license_key,
        "machine_fingerprint": machine_fingerprint,
        "deactivated_at": now.isoformat(),
        "tier": lic.tier,
        "activation_count": lic.activation_count,
        "activations_remaining": lic.max_activations - lic.activation_count,
    }
