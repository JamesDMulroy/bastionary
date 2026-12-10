"""Verified email change routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_not_impersonating
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.email_change as email_change_svc

router = APIRouter(prefix="/auth/email", tags=["auth", "email"])


class EmailChangeRequestBody(BaseModel):
    new_email: EmailStr
    current_password: str


class EmailChangeVerifyBody(BaseModel):
    token: str


@router.post("/change")
async def request_email_change(
    body: EmailChangeRequestBody,
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    """Request a verified email change.

    Validates the current password for step-up security, then sends a
    one-time verification link to the new email address. Any previously
    pending change request is cancelled automatically.
    """
    try:
        result = await email_change_svc.request_email_change(
            db,
            user=user,
            new_email=str(body.new_email),
            current_password=body.current_password,
        )
        return success_response("AUTH.EMAIL_CHANGE_REQUEST", result)
    except BastionError as e:
        return error_response("AUTH.EMAIL_CHANGE_REQUEST", e.code, e.message)


@router.post("/change/verify")
async def verify_email_change(
    body: EmailChangeVerifyBody,
    db: AsyncSession = Depends(get_db),
):
    """Verify the email change using the token sent to the new address.

    This endpoint is intentionally unauthenticated — the token itself is the
    credential, and the user may be accessing it from a different browser/device.
    """
    try:
        result = await email_change_svc.verify_email_change(db, raw_token=body.token)
        return success_response("AUTH.EMAIL_CHANGE_VERIFY", result)
    except BastionError as e:
        return error_response("AUTH.EMAIL_CHANGE_VERIFY", e.code, e.message)


@router.post("/change/cancel")
async def cancel_email_change(
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    """Cancel the current user's pending email change request."""
    try:
        result = await email_change_svc.cancel_email_change(db, user=user)
        return success_response("AUTH.EMAIL_CHANGE_CANCEL", result)
    except BastionError as e:
        return error_response("AUTH.EMAIL_CHANGE_CANCEL", e.code, e.message)
