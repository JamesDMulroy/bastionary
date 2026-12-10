"""Verified email change service."""

import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from models.user import User
from models.email_change import EmailChangeRequest
from utils.errors import ValidationError, NotFoundError, AuthError, ConflictError
from utils.security import verify_password, hash_token
import services.email_sender as mailer

# Token valid for 1 hour
_TOKEN_TTL_MINUTES = 60


async def _cancel_pending(db: AsyncSession, user_id: str) -> None:
    """Mark any non-expired, non-verified requests as cancelled."""
    await db.execute(
        update(EmailChangeRequest)
        .where(
            EmailChangeRequest.user_id == user_id,
            EmailChangeRequest.verified == False,  # noqa: E712
            EmailChangeRequest.cancelled == False,  # noqa: E712
        )
        .values(cancelled=True)
    )


async def request_email_change(
    db: AsyncSession,
    user: User,
    new_email: str,
    current_password: str,
) -> dict:
    """Initiate a verified email change.

    Validates the current password, checks the new email is not already taken,
    cancels any pending change, then sends a verification link to the new address.
    """
    if not verify_password(current_password, user.password_hash):
        raise AuthError("Current password is incorrect")

    new_email = new_email.strip().lower()

    if new_email == user.email.lower():
        raise ValidationError("New email must differ from current email")

    # Check uniqueness
    existing = await db.execute(select(User).where(User.email == new_email))
    if existing.scalar_one_or_none():
        raise ConflictError("That email address is already in use")

    # Also check for an in-flight request targeting the same address
    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
    inflight = await db.execute(
        select(EmailChangeRequest).where(
            EmailChangeRequest.new_email == new_email,
            EmailChangeRequest.verified == False,  # noqa: E712
            EmailChangeRequest.cancelled == False,  # noqa: E712
            EmailChangeRequest.expires_at > now_naive,
        )
    )
    if inflight.scalar_one_or_none():
        raise ConflictError("A pending change to that email already exists")

    # Cancel previous pending requests for this user
    await _cancel_pending(db, user.id)

    raw_token = secrets.token_urlsafe(48)
    token_hash = hash_token(raw_token)
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=_TOKEN_TTL_MINUTES)).replace(tzinfo=None)

    req = EmailChangeRequest(
        user_id=user.id,
        old_email=user.email,
        new_email=new_email,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.add(req)
    await db.flush()
    await db.refresh(req)

    # Build verify URL — clients can override via env; default to localhost for dev
    import os
    from config import get_settings
    base_url = os.environ.get("BASTION_APP_URL", get_settings().app_url)
    verify_url = f"{base_url}/auth/email/change/verify?token={raw_token}"

    mailer.send_raw(
        to=new_email,
        subject="Confirm your new email address",
        html_body=(
            f"<p>You requested an email change for your Bastionary account.</p>"
            f"<p>Click the link below to confirm your new address. "
            f"This link expires in {_TOKEN_TTL_MINUTES} minutes.</p>"
            f"<p><a href=\"{verify_url}\">{verify_url}</a></p>"
            f"<p>If you did not request this change, you can safely ignore this email.</p>"
        ),
    )

    return {
        "request_id": req.id,
        "new_email": new_email,
        "expires_at": expires_at.isoformat(),
        "message": f"Verification email sent to {new_email}",
    }


async def verify_email_change(db: AsyncSession, raw_token: str) -> dict:
    """Apply the email change after the user clicks the verification link."""
    token_hash = hash_token(raw_token)
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    result = await db.execute(
        select(EmailChangeRequest).where(
            EmailChangeRequest.token_hash == token_hash,
            EmailChangeRequest.verified == False,  # noqa: E712
            EmailChangeRequest.cancelled == False,  # noqa: E712
        )
    )
    req: EmailChangeRequest | None = result.scalar_one_or_none()

    if not req:
        raise NotFoundError("Email change request", "token")

    # req.expires_at is stored naive (UTC); compare against a naive `now`.
    if req.expires_at < now:
        raise ValidationError("Verification token has expired")

    # Check the target email is still available (race guard)
    collision = await db.execute(select(User).where(User.email == req.new_email))
    if collision.scalar_one_or_none():
        raise ConflictError("That email address is already in use by another account")

    # Apply the change
    user_result = await db.execute(select(User).where(User.id == req.user_id))
    user: User | None = user_result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", req.user_id)

    old_email = user.email
    user.email = req.new_email
    user.email_verified = True
    req.verified = True

    await db.flush()

    return {
        "old_email": old_email,
        "new_email": req.new_email,
        "message": "Email address updated successfully",
    }


async def cancel_email_change(db: AsyncSession, user: User) -> dict:
    """Cancel the user's pending email change request."""
    result = await db.execute(
        select(EmailChangeRequest).where(
            EmailChangeRequest.user_id == user.id,
            EmailChangeRequest.verified == False,  # noqa: E712
            EmailChangeRequest.cancelled == False,  # noqa: E712
        )
    )
    req: EmailChangeRequest | None = result.scalar_one_or_none()

    if not req:
        raise NotFoundError("Pending email change request", user.id)

    req.cancelled = True
    await db.flush()

    return {"cancelled": True, "request_id": req.id}
