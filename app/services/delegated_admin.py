"""Delegated admin service — scoped admin operations for sub-admins.

Allows a superadmin to grant a user limited administrative powers over a
subset of other users (e.g. within a team or org), without giving them full
superadmin access.  Delegated admins can:

  • List and update users within their allowed scope.
  • Grant / revoke roles within their allowed role set.
  • Cannot escalate privileges beyond their own or grant roles outside
    their allowed set.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from models.permission import Role
from models.user import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# ForbiddenError carries the 403 authorization-denied semantics this module needs;
# aliased so the existing AuthorizationError call sites keep working. (utils.errors
# never defined AuthorizationError — this was a latent broken import.)
from utils.errors import ForbiddenError as AuthorizationError
from utils.errors import NotFoundError

logger = logging.getLogger("bastion.delegated_admin")

_META_KEY = "delegated_admin"


# ── Grant / revoke delegated admin scope ──────────────────────────────────────


async def grant_delegated_admin(
    db: AsyncSession,
    granting_user_id: str,
    target_user_id: str,
    allowed_roles: list[str],
    scope_team_id: str | None = None,
    scope_org_id: str | None = None,
) -> dict:
    """Give *target_user_id* delegated-admin privileges.

    Args:
        db: Async DB session.
        granting_user_id: Must be a superadmin; validated before writing.
        target_user_id: User who will receive delegated admin rights.
        allowed_roles: List of role names the delegated admin may assign.
        scope_team_id: Restrict the delegation to users in this team.
        scope_org_id: Restrict the delegation to users in this org.
    """
    granting_user = await _get_user(db, granting_user_id)
    if not getattr(granting_user, "is_superadmin", False):
        raise AuthorizationError("Only superadmins can grant delegated admin privileges")

    target_user = await _get_user(db, target_user_id)

    meta: dict = target_user.metadata_json or {}
    da: dict = {
        "allowed_roles": allowed_roles,
        "scope_team_id": scope_team_id,
        "scope_org_id": scope_org_id,
        "granted_by": granting_user_id,
        "granted_at": datetime.now(UTC).replace(tzinfo=None).isoformat(),
    }
    meta[_META_KEY] = da
    target_user.metadata_json = meta
    await db.flush()

    logger.info("delegated_admin_granted granter=%s target=%s roles=%s",
                granting_user_id, target_user_id, allowed_roles)
    return {"granted": True, "target_user_id": target_user_id, "scope": da}


async def revoke_delegated_admin(
    db: AsyncSession,
    target_user_id: str,
) -> bool:
    """Remove delegated admin privileges from *target_user_id*."""
    target_user = await _get_user(db, target_user_id)
    meta: dict = target_user.metadata_json or {}
    if _META_KEY not in meta:
        return False
    del meta[_META_KEY]
    target_user.metadata_json = meta
    await db.flush()
    logger.info("delegated_admin_revoked target=%s", target_user_id)
    return True


async def get_delegated_scope(db: AsyncSession, user_id: str) -> dict | None:
    """Return the delegated admin scope for *user_id*, or None if not a delegated admin."""
    user = await _get_user(db, user_id)
    meta: dict = user.metadata_json or {}
    return meta.get(_META_KEY)


# ── Permission operations (used by the delegated admin) ───────────────────────


async def grant_permission(
    db: AsyncSession,
    admin_user_id: str,
    target_user_id: str,
    role_name: str,
) -> bool:
    """Assign *role_name* to *target_user_id* on behalf of a delegated admin.

    Validates that the delegated admin is allowed to assign this role and
    that the target is within the admin's scope.
    """
    admin_scope = await _get_scope_or_raise(db, admin_user_id)
    _check_role_allowed(role_name, admin_scope)

    target_user = await _get_user(db, target_user_id)
    _check_scope(target_user, admin_scope)

    role = await _get_role_by_name(db, role_name)

    meta: dict = target_user.metadata_json or {}
    roles: list[str] = meta.get("roles", [])
    if role.id in roles:
        return False  # already has it

    roles.append(role.id)
    meta["roles"] = roles
    target_user.metadata_json = meta
    await db.flush()

    logger.info("delegated_admin_grant_perm admin=%s target=%s role=%s",
                admin_user_id, target_user_id, role_name)
    return True


async def revoke_permission(
    db: AsyncSession,
    admin_user_id: str,
    target_user_id: str,
    role_name: str,
) -> bool:
    """Remove *role_name* from *target_user_id* on behalf of a delegated admin."""
    admin_scope = await _get_scope_or_raise(db, admin_user_id)
    _check_role_allowed(role_name, admin_scope)

    target_user = await _get_user(db, target_user_id)
    _check_scope(target_user, admin_scope)

    role = await _get_role_by_name(db, role_name)

    meta: dict = target_user.metadata_json or {}
    roles: list[str] = meta.get("roles", [])
    if role.id not in roles:
        return False

    roles.remove(role.id)
    meta["roles"] = roles
    target_user.metadata_json = meta
    await db.flush()

    logger.info("delegated_admin_revoke_perm admin=%s target=%s role=%s",
                admin_user_id, target_user_id, role_name)
    return True


async def check_permission(
    db: AsyncSession,
    admin_user_id: str,
    target_user_id: str,
    role_name: str,
) -> bool:
    """Check whether *target_user_id* has *role_name* (no scope enforcement)."""
    target_user = await _get_user(db, target_user_id)
    role = await _get_role_by_name(db, role_name)
    meta: dict = target_user.metadata_json or {}
    return role.id in meta.get("roles", [])


async def list_managed_users(
    db: AsyncSession,
    admin_user_id: str,
    limit: int = 100,
) -> list[dict]:
    """Return users within the delegated admin's scope."""
    admin_scope = await _get_scope_or_raise(db, admin_user_id)

    result = await db.execute(select(User).limit(limit * 5))
    all_users = result.scalars().all()

    managed = []
    for user in all_users:
        if user.id == admin_user_id:
            continue
        try:
            _check_scope(user, admin_scope)
            managed.append({
                "user_id": user.id,
                "email": user.email,
                "username": user.username,
                "display_name": user.display_name,
            })
        except AuthorizationError:
            pass
        if len(managed) >= limit:
            break

    return managed


# ── Helpers ───────────────────────────────────────────────────────────────────


async def _get_user(db: AsyncSession, user_id: str) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)
    return user


async def _get_role_by_name(db: AsyncSession, role_name: str) -> Role:
    result = await db.execute(select(Role).where(Role.name == role_name))
    role = result.scalar_one_or_none()
    if not role:
        raise NotFoundError("Role", role_name)
    return role


async def _get_scope_or_raise(db: AsyncSession, admin_user_id: str) -> dict:
    scope = await get_delegated_scope(db, admin_user_id)
    if scope is None:
        raise AuthorizationError("User does not have delegated admin privileges")
    return scope


def _check_role_allowed(role_name: str, scope: dict) -> None:
    allowed: list[str] = scope.get("allowed_roles", [])
    if role_name not in allowed:
        raise AuthorizationError(
            f"Delegated admin is not authorized to assign role '{role_name}'"
        )


def _check_scope(user: User, scope: dict) -> None:
    """Raise AuthorizationError if *user* is outside the admin's scope."""
    scope_team = scope.get("scope_team_id")
    scope_org = scope.get("scope_org_id")

    if not scope_team and not scope_org:
        return  # No scope restriction — all users allowed

    meta: dict = user.metadata_json or {}

    if scope_team:
        teams: list[str] = meta.get("team_memberships", [])
        if scope_team in teams:
            return

    if scope_org:
        orgs: list[str] = meta.get("org_memberships", [])
        if scope_org in orgs:
            return

    raise AuthorizationError(
        f"User {user.id} is outside the delegated admin's authorized scope"
    )
