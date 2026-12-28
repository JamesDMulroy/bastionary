"""Feature flags service — DB-persisted, with boolean/percentage/segment types and overrides."""

import hashlib
from dataclasses import dataclass, field
from typing import Any

from models.feature_flag import FeatureFlagModel, FeatureFlagOverride
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

# Flag types
FLAG_BOOLEAN = "boolean"
FLAG_PERCENTAGE = "percentage"
FLAG_SEGMENT = "segment"


@dataclass
class FeatureFlag:
    """Lightweight DTO returned by service functions (keeps router code unchanged)."""
    code: str
    name: str
    description: str = ""
    enabled: bool = True
    flag_type: str = FLAG_BOOLEAN
    tiers: list[str] = field(default_factory=lambda: ["pro", "enterprise"])
    rollout_percentage: int = 100
    segment_rules: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


def _model_to_dto(m: FeatureFlagModel) -> FeatureFlag:
    return FeatureFlag(
        code=m.code,
        name=m.name,
        description=m.description or "",
        enabled=m.enabled,
        flag_type=m.flag_type or FLAG_BOOLEAN,
        tiers=m.tiers or ["pro", "enterprise"],
        rollout_percentage=m.rollout_percentage if m.rollout_percentage is not None else 100,
        segment_rules=m.segment_rules or [],
        metadata=m.metadata_json or {},
    )


# ---------------------------------------------------------------------------
# CRUD (all async, all DB-backed)
# ---------------------------------------------------------------------------

async def create_flag(
    db: AsyncSession,
    code: str,
    name: str,
    description: str = "",
    flag_type: str = FLAG_BOOLEAN,
    tiers: list[str] | None = None,
    rollout_percentage: int = 100,
    segment_rules: list[dict[str, Any]] | None = None,
    enabled: bool = True,
    metadata: dict[str, Any] | None = None,
) -> FeatureFlag:
    """Create or upsert a feature flag in the database."""
    result = await db.execute(
        select(FeatureFlagModel).where(FeatureFlagModel.code == code)
    )
    existing = result.scalar_one_or_none()

    if existing:
        existing.name = name
        existing.description = description
        existing.flag_type = flag_type
        existing.tiers = tiers or ["pro", "enterprise"]
        existing.rollout_percentage = max(0, min(100, rollout_percentage))
        existing.segment_rules = segment_rules or []
        existing.metadata_json = metadata or {}
        existing.enabled = enabled
        await db.flush()
        return _model_to_dto(existing)

    m = FeatureFlagModel(
        code=code,
        name=name,
        description=description,
        enabled=enabled,
        flag_type=flag_type,
        tiers=tiers or ["pro", "enterprise"],
        rollout_percentage=max(0, min(100, rollout_percentage)),
        segment_rules=segment_rules or [],
        metadata_json=metadata or {},
    )
    db.add(m)
    await db.flush()
    return _model_to_dto(m)


async def update_flag(db: AsyncSession, code: str, **updates: Any) -> FeatureFlag | None:
    """Update an existing flag. Returns None if not found."""
    result = await db.execute(
        select(FeatureFlagModel).where(FeatureFlagModel.code == code)
    )
    m = result.scalar_one_or_none()
    if not m:
        return None

    field_map = {"metadata": "metadata_json"}
    for key, value in updates.items():
        col = field_map.get(key, key)
        if hasattr(m, col) and col not in ("code", "id", "created_at"):
            if col == "rollout_percentage" and isinstance(value, int):
                value = max(0, min(100, value))
            if col == "flag_type" and value not in (FLAG_BOOLEAN, FLAG_PERCENTAGE, FLAG_SEGMENT):
                continue  # skip invalid flag_type
            setattr(m, col, value)
    await db.flush()
    return _model_to_dto(m)


async def delete_flag(db: AsyncSession, code: str) -> bool:
    """Delete a flag and its overrides by code."""
    result = await db.execute(
        select(FeatureFlagModel).where(FeatureFlagModel.code == code)
    )
    m = result.scalar_one_or_none()
    if not m:
        return False
    # Delete overrides first, then the flag itself
    await db.execute(
        delete(FeatureFlagOverride).where(FeatureFlagOverride.flag_code == code)
    )
    await db.delete(m)
    await db.flush()
    return True


async def get_flag(db: AsyncSession, code: str) -> FeatureFlag | None:
    result = await db.execute(
        select(FeatureFlagModel).where(FeatureFlagModel.code == code)
    )
    m = result.scalar_one_or_none()
    return _model_to_dto(m) if m else None


async def list_flags(
    db: AsyncSession,
    tier: str | None = None,
    include_disabled: bool = False,
) -> list[FeatureFlag]:
    stmt = select(FeatureFlagModel)
    if not include_disabled:
        stmt = stmt.where(FeatureFlagModel.enabled == True)
    result = await db.execute(stmt)
    flags = [_model_to_dto(m) for m in result.scalars().all()]
    if tier:
        flags = [f for f in flags if tier in f.tiers]
    return flags


# ---------------------------------------------------------------------------
# Overrides (DB-backed)
# ---------------------------------------------------------------------------

async def set_user_override(db: AsyncSession, user_id: str, flag_code: str, enabled: bool) -> None:
    result = await db.execute(
        select(FeatureFlagOverride).where(
            FeatureFlagOverride.user_id == user_id,
            FeatureFlagOverride.flag_code == flag_code,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        existing.enabled = enabled
    else:
        db.add(FeatureFlagOverride(user_id=user_id, flag_code=flag_code, enabled=enabled))
    await db.flush()


async def remove_user_override(db: AsyncSession, user_id: str, flag_code: str) -> bool:
    result = await db.execute(
        select(FeatureFlagOverride).where(
            FeatureFlagOverride.user_id == user_id,
            FeatureFlagOverride.flag_code == flag_code,
        )
    )
    existing = result.scalar_one_or_none()
    if not existing:
        return False
    await db.delete(existing)
    await db.flush()
    return True


async def set_team_override(db: AsyncSession, team_id: str, flag_code: str, enabled: bool) -> None:
    result = await db.execute(
        select(FeatureFlagOverride).where(
            FeatureFlagOverride.team_id == team_id,
            FeatureFlagOverride.flag_code == flag_code,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        existing.enabled = enabled
    else:
        db.add(FeatureFlagOverride(team_id=team_id, flag_code=flag_code, enabled=enabled))
    await db.flush()


async def remove_team_override(db: AsyncSession, team_id: str, flag_code: str) -> bool:
    result = await db.execute(
        select(FeatureFlagOverride).where(
            FeatureFlagOverride.team_id == team_id,
            FeatureFlagOverride.flag_code == flag_code,
        )
    )
    existing = result.scalar_one_or_none()
    if not existing:
        return False
    await db.delete(existing)
    await db.flush()
    return True


async def get_user_overrides(db: AsyncSession, user_id: str) -> dict[str, bool]:
    result = await db.execute(
        select(FeatureFlagOverride).where(FeatureFlagOverride.user_id == user_id)
    )
    return {o.flag_code: o.enabled for o in result.scalars().all()}


async def get_team_overrides(db: AsyncSession, team_id: str) -> dict[str, bool]:
    result = await db.execute(
        select(FeatureFlagOverride).where(FeatureFlagOverride.team_id == team_id)
    )
    return {o.flag_code: o.enabled for o in result.scalars().all()}


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------

def _hash_user_to_bucket(user_id: str, flag_code: str) -> int:
    """Deterministic hash of user+flag to 0-99 for percentage rollout."""
    h = hashlib.sha256(f"{user_id}:{flag_code}".encode()).hexdigest()
    return int(h[:8], 16) % 100


def _match_segment_rule(rule: dict[str, Any], user_attrs: dict[str, Any]) -> bool:
    """Evaluate a single segment rule against user attributes."""
    field_name = rule.get("field", "")
    op = rule.get("op", "eq")
    value = rule.get("value")
    user_value = user_attrs.get(field_name)

    if user_value is None:
        return op in ("not_in", "neq")

    if op == "eq":
        return user_value == value
    elif op == "neq":
        return user_value != value
    elif op == "in":
        return user_value in (value if isinstance(value, list) else [value])
    elif op == "not_in":
        return user_value not in (value if isinstance(value, list) else [value])
    elif op == "gt":
        return user_value > value
    elif op == "gte":
        return user_value >= value
    elif op == "lt":
        return user_value < value
    elif op == "lte":
        return user_value <= value
    elif op == "contains":
        return value in str(user_value)
    elif op == "starts_with":
        return str(user_value).startswith(str(value))
    return False


async def evaluate_flag(
    db: AsyncSession,
    flag_code: str,
    user_id: str | None = None,
    user_tier: str = "free",
    team_id: str | None = None,
    user_attrs: dict[str, Any] | None = None,
) -> bool:
    """Evaluate a feature flag for a given user context.

    Evaluation order:
    1. User override (highest priority)
    2. Team override
    3. Flag disabled -> False
    4. Enterprise tier -> always True
    5. Tier check
    6. Type-specific evaluation (boolean/percentage/segment)
    """
    flag = await get_flag(db, flag_code)
    if not flag:
        return False

    # 1. User override
    if user_id:
        overrides = await get_user_overrides(db, user_id)
        override = overrides.get(flag_code)
        if override is not None:
            return override

    # 2. Team override
    if team_id:
        overrides = await get_team_overrides(db, team_id)
        override = overrides.get(flag_code)
        if override is not None:
            return override

    # 3. Flag disabled
    if not flag.enabled:
        return False

    # 4. Enterprise always gets everything
    if user_tier == "enterprise":
        return True

    # 5. Tier check
    if flag.tiers and user_tier not in flag.tiers:
        return False

    # 6. Type-specific
    if flag.flag_type == FLAG_PERCENTAGE:
        if not user_id:
            return False
        bucket = _hash_user_to_bucket(user_id, flag_code)
        return bucket < flag.rollout_percentage

    elif flag.flag_type == FLAG_SEGMENT:
        if not user_attrs:
            return False
        return all(_match_segment_rule(rule, user_attrs) for rule in flag.segment_rules)

    # Boolean -- tier check already passed
    return True


async def bulk_evaluate(
    db: AsyncSession,
    flag_codes: list[str],
    user_id: str | None = None,
    user_tier: str = "free",
    team_id: str | None = None,
    user_attrs: dict[str, Any] | None = None,
) -> dict[str, bool]:
    """Evaluate multiple flags at once.

    Note: This still issues per-flag queries. For high-volume use cases,
    a batch-prefetch version should be implemented. Current approach is
    correct but O(N) in DB round-trips.
    """
    results = {}
    for code in flag_codes:
        results[code] = await evaluate_flag(db, code, user_id, user_tier, team_id, user_attrs)
    return results


# Legacy compatibility aliases
async def register_flag(
    db: AsyncSession,
    code: str, name: str, description: str = "",
    tiers: list[str] | None = None, enabled: bool = True,
) -> FeatureFlag:
    return await create_flag(db, code=code, name=name, description=description, tiers=tiers, enabled=enabled)


async def check_entitlement(db: AsyncSession, feature_code: str, user_tier: str) -> bool:
    return await evaluate_flag(db, feature_code, user_tier=user_tier)


async def get_tier_features(db: AsyncSession, tier: str) -> list[str]:
    return [f.code for f in await list_flags(db, tier=tier)]


async def bulk_check(db: AsyncSession, feature_codes: list[str], user_tier: str) -> dict[str, bool]:
    return await bulk_evaluate(db, feature_codes, user_tier=user_tier)


# ---------------------------------------------------------------------------
# Default flags — seed into DB on startup
# ---------------------------------------------------------------------------

DEFAULT_FLAGS = [
    ("advanced_formulas", "Advanced Formulas", "FluxSheets advanced formula functions", ["pro", "enterprise"]),
    ("collaboration", "Collaboration", "Real-time multi-user editing", ["pro", "enterprise"]),
    ("ai_assistant", "AI Assistant", "AI-powered assistant features", ["pro", "enterprise"]),
    ("custom_themes", "Custom Themes", "Custom theme creation", ["basic", "pro", "enterprise"]),
    ("export_pdf", "Export PDF", "Export to PDF format", ["pro", "enterprise"]),
    ("api_access", "API Access", "REST API access for integrations", ["enterprise"]),
    ("priority_support", "Priority Support", "Priority support queue", ["enterprise"]),
    ("unlimited_projects", "Unlimited Projects", "No project count limits", ["pro", "enterprise"]),
    ("stream_overlays", "Stream Overlays", "LensLab stream overlay system", ["pro", "enterprise"]),
    ("zone_recipes", "Zone Recipes", "Zoneity launch recipes", ["pro", "enterprise"]),
]


async def register_default_flags(db: AsyncSession) -> None:
    """Seed default feature flags into DB if they don't exist yet."""
    for code, name, desc, tiers in DEFAULT_FLAGS:
        result = await db.execute(
            select(FeatureFlagModel).where(FeatureFlagModel.code == code)
        )
        if not result.scalar_one_or_none():
            db.add(FeatureFlagModel(
                code=code, name=name, description=desc,
                tiers=tiers, enabled=True, flag_type=FLAG_BOOLEAN,
                rollout_percentage=100, segment_rules=[], metadata_json={},
            ))
    await db.flush()
