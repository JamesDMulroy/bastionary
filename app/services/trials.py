from datetime import UTC, datetime, timedelta

from models.license import License
from models.product import Product
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from tenancy import get_current_tenant
from utils.errors import NotFoundError, ValidationError

from services.license import generate_license_key, hash_key


async def create_trial(db, *, app_id, user_id, tier="trial", days=14, max_activations=3) -> License:
    existing = await db.execute(
        select(License).where(License.app_id == app_id, License.user_id == user_id, License.is_trial.is_(True))
    )
    if existing.scalar_one_or_none():
        raise ValidationError("User already has a trial for this app")

    product = (await db.execute(select(Product).where(Product.app_id == app_id))).scalar_one_or_none()
    now = datetime.now(UTC).replace(tzinfo=None)
    key = generate_license_key(product.license_key_prefix if product else None)
    lic = License(
        user_id=user_id, app_id=app_id, key=key, key_hash=hash_key(key), tier=tier,
        status="active", purchase_type="trial", license_type="trial", is_trial=True,
        trial_started_at=now, trial_ends_at=now + timedelta(days=days),
        expires_at=now + timedelta(days=days), max_activations=max_activations,
    )
    try:
        async with db.begin_nested():  # a racing second request hits the unique index
            db.add(lic)
            await db.flush()
    except IntegrityError:
        raise ValidationError("User already has a trial for this app") from None
    await db.refresh(lic)
    return lic


async def check_trial_status(db, *, user_id, app_id) -> dict:
    result = await db.execute(
        select(License).where(License.app_id == app_id, License.user_id == user_id, License.is_trial.is_(True))
    )
    lic = result.scalars().first()
    if not lic:
        return {"has_trial": False, "eligible": True}
    now = datetime.now(UTC).replace(tzinfo=None)
    ends = lic.trial_ends_at
    return {
        "has_trial": True,
        "eligible": False,
        "active": lic.status == "active" and ends is not None and ends > now,
        "license_id": lic.id,
        "trial_ends_at": ends.isoformat() + "Z" if ends else None,
        "days_left": max(0, (ends - now).days) if ends else 0,
    }


async def extend_trial(db, *, license_id, days) -> License:
    result = await db.execute(select(License).where(License.id == license_id, License.is_trial.is_(True)))
    lic = result.scalar_one_or_none()
    tenant = get_current_tenant()
    if not lic or (tenant and lic.tenant_id != tenant):  # another tenant's trial reads as missing
        raise NotFoundError("Trial", license_id)
    end = max(lic.trial_ends_at or datetime.now(UTC).replace(tzinfo=None), datetime.now(UTC).replace(tzinfo=None)) + timedelta(days=days)
    lic.trial_ends_at = lic.expires_at = end
    lic.trial_extended_count += 1
    if lic.status == "expired":
        lic.status = "active"
    await db.flush()
    await db.refresh(lic)
    return lic


async def expire_trials(db) -> int:
    result = await db.execute(
        select(License).where(License.is_trial.is_(True), License.status == "active")
    )
    now = datetime.now(UTC).replace(tzinfo=None)
    count = 0
    for lic in result.scalars():
        if lic.trial_ends_at is not None and lic.trial_ends_at < now:
            lic.status = "expired"
            count += 1
    await db.flush()
    return count
