"""Config export/import — SYS.EXPORT_CONFIG and SYS.IMPORT_CONFIG.

Exports and imports the full configuration state of Bastionary:
- Roles and permissions
- Feature flags and overrides
- Webhook endpoints
- Products
- Auth hooks

This enables environment parity (staging -> production), disaster recovery,
and GitOps workflows.
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession



async def export_config(db: AsyncSession) -> dict:
    """Export all configurable state as a JSON-serializable dict.

    Does NOT export users, sessions, licenses, or audit logs (those are data,
    not configuration).
    """
    config = {
        "exported_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
        "version": "1.0",
        "roles": await _export_roles(db),
        "permissions": await _export_permissions(db),
        "feature_flags": await _export_feature_flags(db),
        "products": await _export_products(db),
        "webhook_endpoints": await _export_webhook_endpoints(db),
        "auth_hooks": await _export_auth_hooks(db),
    }
    return config


async def import_config(db: AsyncSession, config: dict, merge: bool = True) -> dict:
    """Import configuration from an exported dict.

    If merge=True, existing items are updated and new ones are added.
    If merge=False, existing items are replaced (destructive).

    Returns a summary of what was imported.
    """
    summary = {
        "roles": 0,
        "permissions": 0,
        "feature_flags": 0,
        "products": 0,
        "webhook_endpoints": 0,
        "auth_hooks": 0,
        "errors": [],
    }

    # Import roles
    if "roles" in config:
        count = await _import_roles(db, config["roles"], merge)
        summary["roles"] = count

    # Import permissions
    if "permissions" in config:
        count = await _import_permissions(db, config["permissions"], merge)
        summary["permissions"] = count

    # Import feature flags
    if "feature_flags" in config:
        count = await _import_feature_flags(db, config["feature_flags"], merge)
        summary["feature_flags"] = count

    # Import products
    if "products" in config:
        count = await _import_products(db, config["products"], merge)
        summary["products"] = count

    # Import webhook endpoints
    if "webhook_endpoints" in config:
        count = await _import_webhook_endpoints(db, config["webhook_endpoints"], merge)
        summary["webhook_endpoints"] = count

    # Import auth hooks
    if "auth_hooks" in config:
        count = await _import_auth_hooks(db, config["auth_hooks"], merge)
        summary["auth_hooks"] = count

    await db.flush()
    return summary


# ── Export helpers ─────────────────────────────────────────────────────────────

async def _export_roles(db: AsyncSession) -> list[dict]:
    from models.permission import Role
    result = await db.execute(select(Role))
    return [
        {"id": r.id, "name": r.name, "description": r.description,
         "team_id": r.team_id, "created_at": r.created_at.isoformat() if r.created_at else None}
        for r in result.scalars().all()
    ]


async def _export_permissions(db: AsyncSession) -> list[dict]:
    from models.permission import Permission
    result = await db.execute(select(Permission))
    return [
        {"id": p.id, "code": p.code, "description": p.description, "category": p.category,
         "app_id": p.app_id}
        for p in result.scalars().all()
    ]


async def _export_feature_flags(db: AsyncSession) -> list[dict]:
    from models.feature_flag import FeatureFlagModel as FeatureFlag
    result = await db.execute(select(FeatureFlag))
    return [
        {"id": f.id, "code": f.code, "name": f.name, "description": f.description,
         "enabled": f.enabled, "rollout_percentage": f.rollout_percentage,
         "flag_type": f.flag_type, "tiers": f.tiers,
         "segment_rules": f.segment_rules, "metadata_json": f.metadata_json}
        for f in result.scalars().all()
    ]


async def _export_products(db: AsyncSession) -> list[dict]:
    from models.product import Product
    result = await db.execute(select(Product))
    return [
        {"id": p.id, "name": p.name, "slug": p.slug, "description": p.description,
         "price_cents": p.price_cents, "currency": p.currency, "is_active": p.is_active,
         "stripe_product_id": p.stripe_product_id, "stripe_price_id": p.stripe_price_id}
        for p in result.scalars().all()
    ]


async def _export_webhook_endpoints(db: AsyncSession) -> list[dict]:
    from models.webhook import WebhookEndpoint
    result = await db.execute(select(WebhookEndpoint))
    return [
        {"id": w.id, "url": w.url, "events": w.events, "active": w.active,
         "description": w.description}
        for w in result.scalars().all()
    ]


async def _export_auth_hooks(db: AsyncSession) -> list[dict]:
    from services.auth_hooks import AuthHook
    result = await db.execute(select(AuthHook))
    return [
        {"id": h.id, "name": h.name, "trigger": h.trigger, "url": h.url,
         "enabled": h.enabled, "timeout_ms": h.timeout_ms, "order": h.order}
        for h in result.scalars().all()
    ]


# ── Import helpers ────────────────────────────────────────────────────────────

async def _import_roles(db: AsyncSession, roles: list[dict], merge: bool) -> int:
    from models.permission import Role
    count = 0
    for r in roles:
        result = await db.execute(select(Role).where(Role.name == r.get("name")))
        existing = result.scalar_one_or_none()
        if existing:
            if merge:
                existing.description = r.get("description", existing.description)
                count += 1
        else:
            new = Role(name=r["name"], description=r.get("description", ""))
            db.add(new)
            count += 1
    return count


async def _import_permissions(db: AsyncSession, perms: list[dict], merge: bool) -> int:
    from models.permission import Permission
    count = 0
    for p in perms:
        result = await db.execute(select(Permission).where(Permission.code == p.get("code")))
        existing = result.scalar_one_or_none()
        if existing:
            if merge:
                existing.description = p.get("description", existing.description)
                existing.category = p.get("category", existing.category)
                count += 1
        else:
            new = Permission(
                code=p["code"],
                description=p.get("description", ""),
                category=p.get("category", ""),
                app_id=p.get("app_id"),
            )
            db.add(new)
            count += 1
    return count


async def _import_feature_flags(db: AsyncSession, flags: list[dict], merge: bool) -> int:
    from models.feature_flag import FeatureFlagModel as FeatureFlag
    count = 0
    for f in flags:
        result = await db.execute(select(FeatureFlag).where(FeatureFlag.code == f.get("code")))
        existing = result.scalar_one_or_none()
        if existing:
            if merge:
                existing.name = f.get("name", existing.name)
                existing.description = f.get("description", existing.description)
                existing.enabled = f.get("enabled", existing.enabled)
                existing.rollout_percentage = f.get("rollout_percentage", existing.rollout_percentage)
                count += 1
        else:
            new = FeatureFlag(
                code=f["code"], name=f.get("name", f["code"]),
                description=f.get("description", ""),
                enabled=f.get("enabled", False),
                rollout_percentage=f.get("rollout_percentage", 0),
            )
            db.add(new)
            count += 1
    return count


async def _import_products(db: AsyncSession, products: list[dict], merge: bool) -> int:
    from models.product import Product
    count = 0
    for p in products:
        result = await db.execute(select(Product).where(Product.slug == p.get("slug")))
        existing = result.scalar_one_or_none()
        if existing:
            if merge:
                for key in ("name", "description", "price_cents", "currency", "is_active"):
                    if key in p:
                        setattr(existing, key, p[key])
                count += 1
        else:
            new = Product(
                name=p["name"], slug=p["slug"],
                description=p.get("description", ""),
                price_cents=p.get("price_cents", 0),
                currency=p.get("currency", "usd"),
                is_active=p.get("is_active", True),
            )
            db.add(new)
            count += 1
    return count


async def _import_webhook_endpoints(db: AsyncSession, endpoints: list[dict], merge: bool) -> int:
    from models.webhook import WebhookEndpoint
    count = 0
    for w in endpoints:
        result = await db.execute(select(WebhookEndpoint).where(WebhookEndpoint.url == w.get("url")))
        existing = result.scalar_one_or_none()
        if existing:
            if merge:
                existing.events = w.get("events", existing.events)
                existing.active = w.get("active", existing.active)
                count += 1
        else:
            new = WebhookEndpoint(
                url=w["url"],
                events=w.get("events", ""),
                active=w.get("active", True),
                description=w.get("description", ""),
            )
            db.add(new)
            count += 1
    return count


async def _import_auth_hooks(db: AsyncSession, hooks: list[dict], merge: bool) -> int:
    from services.auth_hooks import AuthHook
    count = 0
    for h in hooks:
        result = await db.execute(
            select(AuthHook).where(AuthHook.name == h.get("name"), AuthHook.trigger == h.get("trigger"))
        )
        existing = result.scalar_one_or_none()
        if existing:
            if merge:
                existing.url = h.get("url", existing.url)
                existing.enabled = h.get("enabled", existing.enabled)
                existing.timeout_ms = h.get("timeout_ms", existing.timeout_ms)
                existing.order = h.get("order", existing.order)
                count += 1
        else:
            new = AuthHook(
                name=h["name"], trigger=h["trigger"], url=h["url"],
                enabled=h.get("enabled", True),
                timeout_ms=h.get("timeout_ms", 5000),
                order=h.get("order", 0),
            )
            db.add(new)
            count += 1
    return count
