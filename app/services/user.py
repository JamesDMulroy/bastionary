"""User service — get, update, delete, list, search, change password."""

import logging

from models.user import User
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import AuthError, ConflictError, ForbiddenError, NotFoundError, ValidationError
from utils.security import hash_password, verify_password

logger = logging.getLogger("bastion.user")


async def get_user(db: AsyncSession, user_id: str) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)
    return user


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def update_user(db: AsyncSession, user_id: str,
                      display_name: str | None = None,
                      avatar_url: str | None = None,
                      username: str | None = None,
                      email: str | None = None,
                      current_password: str | None = None,
                      self_service: bool = False) -> User:
    user = await get_user(db, user_id)

    username_change: tuple[str, str] | None = None  # (old, new) — logged after flush

    if username is not None and username != user.username:
        result = await db.execute(select(User).where(User.username == username))
        if result.scalar_one_or_none():
            raise ConflictError(f"Username '{username}' already taken")

        # Enforce username change cooldown (BEFORE mutation, so a cooldown
        # rejection leaves the user untouched).
        try:
            from services.username_cooldown import check_cooldown
            cooldown = await check_cooldown(db, user_id)
            if not cooldown["allowed"]:
                raise ValidationError(
                    f"Username change on cooldown. Try again in {cooldown['days_remaining']} days."
                )
        except ValidationError:
            raise
        except Exception:
            logger.exception("username_cooldown_check_failed user=%s", user_id)
        username_change = (user.username, username)
        user.username = username

    if email is not None and email != user.email:
        result = await db.execute(select(User).where(User.email == email))
        if result.scalar_one_or_none():
            raise ConflictError(f"Email '{email}' already in use")
        if self_service:
            # The email address is the account-recovery channel: changing it
            # with only a bearer token would turn one stolen token into a full
            # takeover. The account owner must prove the password again, and
            # the new address starts unverified.
            if not current_password or not user.password_hash or not verify_password(
                current_password, user.password_hash
            ):
                raise AuthError("Current password is required to change the email address")
            user.email_verified = False
        user.email = email

    if display_name is not None:
        user.display_name = display_name
    if avatar_url is not None:
        user.avatar_url = avatar_url

    # users.username / users.email are unique; surface a concurrent change that
    # slipped past the pre-checks as a clean 409, not an uncaught IntegrityError
    # -> generic INTERNAL_ERROR (NXT-39). The savepoint rolls back only the failed
    # update so the outer txn stays alive.
    try:
        async with db.begin_nested():
            await db.flush()
    except IntegrityError:
        raise ConflictError("Username or email already in use")

    # Record the username-change history only after the change is durably flushed.
    if username_change is not None:
        try:
            from services.username_cooldown import record_change
            await record_change(db, user_id, username_change[0], username_change[1])
        except Exception:
            logger.exception("username_change_record_failed user=%s", user_id)

    await db.refresh(user)
    return user


async def change_password(db: AsyncSession, user_id: str,
                          current_password: str, new_password: str) -> None:
    from models.user import Session
    from sqlalchemy import update as sql_update

    user = await get_user(db, user_id)
    if not verify_password(current_password, user.password_hash):
        raise AuthError("Current password is incorrect")
    if len(new_password) < 8:
        raise ValidationError("Password must be at least 8 characters")
    user.password_hash = hash_password(new_password)

    # Revoke all existing sessions — password change invalidates everything
    await db.execute(
        sql_update(Session)
        .where(Session.user_id == user_id, Session.revoked == False)
        .values(revoked=True)
    )

    # Record password change for expiry tracking
    try:
        from services.password_expiry import record_password_change
        await record_password_change(db, user_id)
    except Exception:
        logger.exception("password_change_record_failed user=%s", user_id)

    await db.flush()


_ALLOWED_SORT_FIELDS = {"created_at", "email", "username", "display_name", "is_active"}


async def list_users(db: AsyncSession, page: int = 1, per_page: int = 50,
                     sort_by: str = "created_at", sort_dir: str = "desc") -> dict:
    total_result = await db.execute(select(func.count(User.id)))
    total = total_result.scalar()

    if sort_by not in _ALLOWED_SORT_FIELDS:
        sort_by = "created_at"
    col = getattr(User, sort_by, User.created_at)
    order = col.desc() if sort_dir == "desc" else col.asc()

    result = await db.execute(
        select(User).order_by(order).offset((page - 1) * per_page).limit(per_page)
    )
    users = result.scalars().all()
    return {"items": users, "total": total, "page": page, "per_page": per_page}


async def search_users(db: AsyncSession, query: str,
                       page: int = 1, per_page: int = 20) -> dict:
    pattern = f"%{query}%"
    where = or_(
        User.email.ilike(pattern),
        User.username.ilike(pattern),
        User.display_name.ilike(pattern),
    )

    total_result = await db.execute(select(func.count(User.id)).where(where))
    total = total_result.scalar()

    result = await db.execute(
        select(User).where(where).offset((page - 1) * per_page).limit(per_page)
    )
    users = result.scalars().all()
    return {"items": users, "total": total, "page": page, "per_page": per_page}


async def set_user_active(db: AsyncSession, actor: User, user_id: str, active: bool) -> User:
    """Disable or re-enable an account. Disabling ends every session and trusted device.

    Sign-in, token refresh, the OIDC code exchange and require_user already refuse
    a disabled account; ending its sessions makes the lock take effect at once.
    Nobody disables themselves (no lock-out), and only a superadmin may change
    a superadmin's account.
    """
    target = await get_user(db, user_id)
    if target.id == actor.id and not active:
        raise ForbiddenError("You cannot disable your own account")
    if target.is_superadmin and not actor.is_superadmin:
        raise ForbiddenError("Only a superadmin can change an administrator's account")
    target.is_active = active
    await db.flush()
    if not active:
        from services.session_service import revoke_all_sessions
        from services.trusted_devices import revoke_all_devices
        await revoke_all_sessions(db, target.id)
        await revoke_all_devices(db, target.id)
    await db.refresh(target)
    logger.info("user_set_active actor=%s target=%s active=%s", actor.id, target.id, active)
    return target


async def delete_user(db: AsyncSession, user_id: str) -> None:
    user = await get_user(db, user_id)
    await db.delete(user)
    await db.flush()
