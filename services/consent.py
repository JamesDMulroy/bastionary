"""Consent management — GDPR-compliant consent tracking.

Implements the [MISSING] "Consent CRUD", "Consent tracking per user",
and "Consent versioning" features.
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models.consent import ConsentType, UserConsent
from utils.errors import ConflictError


# ── Consent Type CRUD ─────────────────────────────────────────────────────────

async def create_consent_type(db: AsyncSession, code: str, name: str,
                               description: str = "", required: bool = False) -> dict:
    ct = ConsentType(key=code, name=name, description=description, required=required)
    # consent_types.key is unique; a duplicate code must surface as a clean 409
    # ConflictError, not an uncaught IntegrityError -> generic INTERNAL_ERROR
    # (NXT-39 / NXT-43(f)). The savepoint rolls back only the failed insert.
    try:
        async with db.begin_nested():
            db.add(ct)
            await db.flush()
    except IntegrityError:
        raise ConflictError(f"Consent type '{code}' already exists")
    await db.refresh(ct)
    return _type_to_dict(ct)


async def list_consent_types(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(ConsentType).order_by(ConsentType.key))
    return [_type_to_dict(ct) for ct in result.scalars().all()]


async def update_consent_type(db: AsyncSession, code: str, **kwargs) -> dict | None:
    result = await db.execute(select(ConsentType).where(ConsentType.key == code))
    ct = result.scalar_one_or_none()
    if not ct:
        return None

    bump_version = False
    for attr, value in kwargs.items():
        if attr == "description" and value != ct.description:
            ct.description = value
            bump_version = True  # Terms changed
        elif attr == "name":
            ct.name = value
        elif attr == "required":
            ct.required = value

    if bump_version:
        ct.version += 1
    ct.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    await db.refresh(ct)
    return _type_to_dict(ct)


async def delete_consent_type(db: AsyncSession, code: str) -> bool:
    result = await db.execute(select(ConsentType).where(ConsentType.key == code))
    ct = result.scalar_one_or_none()
    if not ct:
        return False
    await db.delete(ct)
    await db.flush()
    return True


# ── User Consent Recording ────────────────────────────────────────────────────

async def record_consent(db: AsyncSession, user_id: str, consent_code: str,
                          granted: bool, ip: str | None = None,
                          user_agent: str | None = None) -> dict:
    """Record a user's consent decision. Always creates a new record (audit trail)."""
    result = await db.execute(
        select(ConsentType).where(ConsentType.key == consent_code)
    )
    ct = result.scalar_one_or_none()
    if not ct:
        from utils.errors import NotFoundError
        raise NotFoundError("ConsentType", consent_code)

    record = UserConsent(
        user_id=user_id,
        consent_type_id=ct.id,
        consent_code=consent_code,
        version_at_grant=ct.version,
        granted=granted,
        ip_address=ip,
        user_agent=user_agent[:512] if user_agent else None,
    )
    db.add(record)
    await db.flush()

    return {
        "consent_code": consent_code,
        "version": ct.version,
        "granted": granted,
        "recorded_at": record.granted_at.isoformat() if record.granted_at else None,
    }


async def get_user_consents(db: AsyncSession, user_id: str) -> list[dict]:
    """Get the latest consent decision per consent type for a user."""
    # Get all consent types
    types_result = await db.execute(select(ConsentType).order_by(ConsentType.key))
    consent_types = types_result.scalars().all()

    consents = []
    for ct in consent_types:
        # Get latest decision for this type
        result = await db.execute(
            select(UserConsent).where(
                UserConsent.user_id == user_id,
                UserConsent.consent_code == ct.key,
            ).order_by(UserConsent.granted_at.desc()).limit(1)
        )
        latest = result.scalar_one_or_none()

        consents.append({
            "consent_code": ct.key,
            "name": ct.name,
            "description": ct.description,
            "current_version": ct.version,
            "required": ct.required,
            "granted": latest.granted if latest else None,
            "consented_version": latest.version_at_grant if latest else None,
            "needs_renewal": latest.version_at_grant < ct.version if latest and latest.granted else None,
            "last_updated": latest.granted_at.isoformat() if (latest and latest.granted_at) else None,
        })

    return consents


async def get_consent_history(db: AsyncSession, user_id: str,
                                consent_code: str | None = None,
                                limit: int = 50) -> list[dict]:
    """Get full consent history for audit purposes."""
    q = select(UserConsent).where(
        UserConsent.user_id == user_id
    ).order_by(UserConsent.granted_at.desc()).limit(limit)

    if consent_code:
        q = q.where(UserConsent.consent_code == consent_code)

    result = await db.execute(q)
    return [
        {
            "consent_code": r.consent_code,
            "version": r.version_at_grant,
            "granted": r.granted,
            "ip_address": r.ip_address,
            "granted_at": r.granted_at.isoformat() if r.granted_at else None,
        }
        for r in result.scalars().all()
    ]


def _type_to_dict(ct: ConsentType) -> dict:
    return {
        "id": ct.id,
        "code": ct.key,
        "name": ct.name,
        "description": ct.description,
        "version": ct.version,
        "required": ct.required,
        "created_at": ct.created_at.isoformat() if ct.created_at else None,
        "updated_at": ct.updated_at.isoformat() if ct.updated_at else None,
    }
