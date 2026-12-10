"""Entitlement service — check feature access for users based on license tier."""

from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.entitlement import Entitlement, UserEntitlementOverride
from models.license import License
from utils.errors import NotFoundError


async def check_entitlement(
    db: AsyncSession, user_id: str, product_id: str, feature_key: str
) -> dict:
    """Check if a user is entitled to a feature. Returns access info."""
    # Check user-level override first
    override = await db.execute(
        select(UserEntitlementOverride).where(
            UserEntitlementOverride.user_id == user_id,
            UserEntitlementOverride.feature_key == feature_key,
        )
    )
    override_row = override.scalar_one_or_none()
    if override_row:
        # Check expiry
        if override_row.expires_at:
            exp = override_row.expires_at.replace(tzinfo=timezone.utc) if override_row.expires_at.tzinfo is None else override_row.expires_at
            if datetime.now(timezone.utc) > exp:
                pass  # Expired override, fall through to normal check
            else:
                return {
                    "entitled": override_row.enabled,
                    "source": "override",
                    "limit": override_row.limit_value,
                    "reason": override_row.reason,
                }
        else:
            return {
                "entitled": override_row.enabled,
                "source": "override",
                "limit": override_row.limit_value,
                "reason": override_row.reason,
            }

    # Get user's license tier for this product
    lic_result = await db.execute(
        select(License).where(
            License.user_id == user_id,
            License.app_id == product_id,
            License.status == "active",
        ).order_by(License.created_at.desc()).limit(1)
    )
    lic = lic_result.scalar_one_or_none()
    if not lic:
        return {"entitled": False, "source": "no_license", "limit": None}

    tier = lic.tier or "standard"

    # Check entitlement for this tier
    ent_result = await db.execute(
        select(Entitlement).where(
            Entitlement.product_id == product_id,
            Entitlement.feature_key == feature_key,
            Entitlement.tier == tier,
        )
    )
    ent = ent_result.scalar_one_or_none()

    if not ent:
        # No entitlement defined = feature available to all tiers
        return {"entitled": True, "source": "default", "limit": None}

    return {
        "entitled": ent.enabled,
        "source": "entitlement",
        "tier": tier,
        "limit": ent.limit_value,
    }


async def list_entitlements(db: AsyncSession, product_id: str, tier: str | None = None) -> list[dict]:
    """List all entitlements for a product, optionally filtered by tier."""
    query = select(Entitlement).where(Entitlement.product_id == product_id)
    if tier:
        query = query.where(Entitlement.tier == tier)
    result = await db.execute(query.order_by(Entitlement.feature_key))
    rows = result.scalars().all()
    return [
        {
            "id": e.id,
            "feature_key": e.feature_key,
            "tier": e.tier,
            "enabled": e.enabled,
            "limit": e.limit_value,
            "description": e.description,
        }
        for e in rows
    ]


async def set_entitlement(
    db: AsyncSession, product_id: str, feature_key: str, tier: str,
    enabled: bool = True, limit_value: int | None = None, description: str | None = None,
) -> dict:
    """Create or update an entitlement."""
    result = await db.execute(
        select(Entitlement).where(
            Entitlement.product_id == product_id,
            Entitlement.feature_key == feature_key,
            Entitlement.tier == tier,
        )
    )
    ent = result.scalar_one_or_none()

    if ent:
        ent.enabled = enabled
        if limit_value is not None:
            ent.limit_value = limit_value
        if description is not None:
            ent.description = description
    else:
        ent = Entitlement(
            product_id=product_id,
            feature_key=feature_key,
            tier=tier,
            enabled=enabled,
            limit_value=limit_value,
            description=description,
        )
        db.add(ent)

    await db.flush()
    await db.refresh(ent)
    return {
        "id": ent.id,
        "feature_key": ent.feature_key,
        "tier": ent.tier,
        "enabled": ent.enabled,
        "limit": ent.limit_value,
    }


async def set_user_override(
    db: AsyncSession, user_id: str, feature_key: str,
    enabled: bool = True, limit_value: int | None = None,
    reason: str | None = None, expires_at: datetime | None = None,
) -> dict:
    """Set a per-user entitlement override."""
    result = await db.execute(
        select(UserEntitlementOverride).where(
            UserEntitlementOverride.user_id == user_id,
            UserEntitlementOverride.feature_key == feature_key,
        )
    )
    override = result.scalar_one_or_none()

    if override:
        override.enabled = enabled
        override.limit_value = limit_value
        override.reason = reason
        override.expires_at = expires_at
    else:
        override = UserEntitlementOverride(
            user_id=user_id,
            feature_key=feature_key,
            enabled=enabled,
            limit_value=limit_value,
            reason=reason,
            expires_at=expires_at,
        )
        db.add(override)

    await db.flush()
    return {"user_id": user_id, "feature_key": feature_key, "enabled": enabled}


async def delete_entitlement(db: AsyncSession, entitlement_id: str) -> bool:
    """Delete an entitlement by ID."""
    result = await db.execute(select(Entitlement).where(Entitlement.id == entitlement_id))
    ent = result.scalar_one_or_none()
    if not ent:
        raise NotFoundError("Entitlement not found")
    await db.delete(ent)
    await db.flush()
    return True
