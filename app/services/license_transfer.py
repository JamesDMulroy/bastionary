"""License transfer service."""

from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone

from sqlalchemy import select, update

from models.license import License
from models.license_machine import LicenseMachine
from models.user import User
from utils.errors import NotFoundError, ValidationError


async def transfer_license(
    db: AsyncSession,
    license_id: str,
    from_user_id: str,
    to_user_id: str,
) -> License:
    """Transfer a license from one user to another."""
    result = await db.execute(select(License).where(License.id == license_id))
    lic = result.scalar_one_or_none()
    if not lic:
        raise NotFoundError("License", license_id)

    if lic.user_id != from_user_id:
        raise ValidationError("You do not own this license")

    if lic.status != "active":
        raise ValidationError("Only active licenses can be transferred")

    result = await db.execute(select(User).where(User.id == to_user_id))
    target = result.scalar_one_or_none()
    if not target:
        raise NotFoundError("User", to_user_id)

    # Deactivate every machine the previous owner activated. Resetting the
    # counter alone left those machines valid, so each transfer minted a fresh
    # set of activations on top of the old ones.
    await db.execute(
        update(LicenseMachine)
        .where(LicenseMachine.license_id == lic.id, LicenseMachine.is_active == True)
        .values(is_active=False, deactivated_at=datetime.now(timezone.utc).replace(tzinfo=None))
    )
    lic.user_id = to_user_id
    lic.machine_fingerprint = None
    lic.activation_count = 0
    await db.flush()
    await db.refresh(lic)
    return lic
