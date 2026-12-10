from datetime import datetime, timezone
from sqlalchemy import select
from models.entitlement import Entitlement, UserEntitlementOverride
from models.license import License

async def explain_entitlement(db, user_id, product_id, feature_key):
    steps = []
    out = {
        "user_id": user_id,
        "product_id": product_id,
        "feature_key": feature_key,
        "entitled": False,
        "source": None,
        "limit": None,
        "tier": None,
        "steps": steps,
        "reason": "",
    }

    ov_stmt = select(UserEntitlementOverride).where(
        UserEntitlementOverride.user_id == user_id,
        UserEntitlementOverride.feature_key == feature_key,
    )
    override = (await db.execute(ov_stmt)).scalar_one_or_none()
    if override is not None:
        expired = False
        if override.expires_at is not None:
            exp = override.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            expired = datetime.now(timezone.utc) > exp
        if not expired:
            steps.append({"step": "user override lookup", "result": "found enabled=" + str(override.enabled)})
            out["entitled"] = bool(override.enabled)
            out["source"] = "override"
            out["limit"] = override.limit_value
            out["reason"] = "Granted by per-user override" if override.enabled else "Blocked by per-user override"
            return out
        steps.append({"step": "user override lookup", "result": "found but expired"})
    else:
        steps.append({"step": "user override lookup", "result": "none"})

    lic_stmt = (
        select(License)
        .where(
            License.user_id == user_id,
            License.app_id == product_id,
            License.status == "active",
        )
        .order_by(License.created_at.desc())
        .limit(1)
    )
    lic = (await db.execute(lic_stmt)).scalar_one_or_none()
    if lic is None:
        steps.append({"step": "active license lookup", "result": "no active license"})
        out["source"] = "no_license"
        out["reason"] = "No active license for product"
        return out
    tier = lic.tier or "standard"
    out["tier"] = tier
    steps.append({"step": "active license lookup", "result": "found tier=" + tier})

    ent_stmt = select(Entitlement).where(
        Entitlement.product_id == product_id,
        Entitlement.feature_key == feature_key,
        Entitlement.tier == tier,
    )
    ent = (await db.execute(ent_stmt)).scalar_one_or_none()
    if ent is None:
        steps.append({"step": "tier entitlement lookup", "result": "none, default allow"})
        out["entitled"] = True
        out["source"] = "default"
        out["reason"] = "No tier entitlement defined, allowed by default"
        return out
    steps.append({"step": "tier entitlement lookup", "result": "found enabled=" + str(ent.enabled)})
    out["entitled"] = bool(ent.enabled)
    out["source"] = "entitlement"
    out["limit"] = ent.limit_value
    out["reason"] = "Tier " + tier + " entitlement enabled=" + str(ent.enabled)
    return out
