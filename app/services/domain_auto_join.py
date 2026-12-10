"""Domain auto-join — automatically add a new user to an organization when their
email domain matches the org's verified domains.

Called from the registration flow after a user's email is verified.

Usage:
    from services.domain_auto_join import auto_join_by_email

    joined_org = await auto_join_by_email(db, user)
"""

from __future__ import annotations

import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User

logger = logging.getLogger("bastion.domain_auto_join")


async def get_verified_domains(db: AsyncSession) -> dict[str, str]:
    """Return mapping {domain: org_id} for all verified org domains.

    Returns empty dict if the domain_verifications table doesn't exist yet.
    """
    try:
        result = await db.execute(
            text("SELECT domain, org_id FROM domain_verifications WHERE verified = 1")
        )
        return {row[0].lower(): row[1] for row in result.fetchall()}
    except Exception:
        return {}


async def auto_join_by_email(db: AsyncSession, user: User) -> str | None:
    """If the user's email domain matches a verified org, add them as a member.

    Returns the org_id that was joined, or None if no match or already a member.
    """
    if not user.email:
        return None

    parts = user.email.rsplit("@", 1)
    if len(parts) != 2:
        return None
    domain = parts[1].lower()

    verified = await get_verified_domains(db)
    org_id = verified.get(domain)
    if not org_id:
        return None

    try:
        existing = await db.execute(
            text(
                "SELECT 1 FROM organization_members "
                "WHERE org_id = :org_id AND user_id = :uid LIMIT 1"
            ),
            {"org_id": org_id, "uid": user.id},
        )
        if existing.fetchone():
            return None  # Already a member

        await db.execute(
            text(
                "INSERT OR IGNORE INTO organization_members (org_id, user_id, role) "
                "VALUES (:org_id, :uid, 'member')"
            ),
            {"org_id": org_id, "uid": user.id},
        )
        await db.flush()
        logger.info("auto_join_domain user=%s org=%s domain=%s", user.id, org_id, domain)
        return org_id
    except Exception:
        logger.exception("auto_join_domain_error user=%s domain=%s", user.id, domain)
        return None
