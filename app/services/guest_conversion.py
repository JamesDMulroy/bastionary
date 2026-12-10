"""Guest-to-registered account conversion — upgrade anonymous guests to full users.

Implements the [MISSING] "Anonymous-to-registered conversion" feature.
Allows a guest session to be promoted to a full user account, preserving
any data associated with the guest_id.
"""

import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User
from utils.security import hash_password, create_access_token, create_refresh_token, hash_token
from utils.errors import AuthError, ConflictError, ValidationError
from services.guest_auth import validate_guest_token

logger = logging.getLogger("bastion.guest_conversion")


async def convert_guest_to_user(
    db: AsyncSession,
    guest_token: str,
    email: str,
    username: str,
    password: str,
    display_name: str | None = None,
) -> dict:
    """Convert a guest session into a full registered user.

    1. Validates the guest token
    2. Creates a new user account
    3. Returns full auth tokens + guest_id mapping for data migration

    The caller can use the guest_id to migrate any guest-associated data.
    """
    # Validate guest token
    guest_claims = validate_guest_token(guest_token)
    guest_id = guest_claims.get("sub")
    if not guest_id:
        raise AuthError("Invalid guest token")

    # Validate inputs
    if len(password) < 8:
        raise ValidationError("Password must be at least 8 characters")

    # Check for existing accounts
    result = await db.execute(select(User).where(User.email == email))
    if result.scalar_one_or_none():
        raise ConflictError(f"Email '{email}' already in use")

    result = await db.execute(select(User).where(User.username == username))
    if result.scalar_one_or_none():
        raise ConflictError(f"Username '{username}' already taken")

    # Create the user
    user = User(
        email=email,
        username=username,
        password_hash=hash_password(password),
        display_name=display_name or username,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    # Generate full auth tokens
    # Session-bound tokens, issued the same way as after a normal login.
    from services.auth import create_login_session
    tokens = await create_login_session(db, user)
    access_token = tokens["access_token"]
    refresh_tok = tokens["refresh_token"]

    logger.info("guest_converted guest_id=%s user_id=%s email=%s", guest_id, user.id, email)

    return {
        "user_id": user.id,
        "guest_id": guest_id,
        "email": email,
        "username": username,
        "access_token": access_token,
        "refresh_token": refresh_tok,
        "token_type": "bearer",
        "converted": True,
    }
