"""Account recovery routes — request recovery, verify code, reset password."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_not_impersonating
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.account_recovery as recovery_svc

router = APIRouter(prefix="/account-recovery", tags=["auth", "account-recovery"])


class RequestRecoveryParams(BaseModel):
    email: EmailStr


class VerifyRecoveryCodeParams(BaseModel):
    code: str = Field(..., min_length=1, max_length=1024)


class ResetPasswordParams(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=256)
    code: str = Field(..., min_length=1, max_length=1024)


# ── Routes ────────────────────────────────────────────────────────────────────


@router.post("/request")
async def request_recovery(
    body: RequestRecoveryParams,
    db: AsyncSession = Depends(get_db),
):
    """Begin an account recovery flow for the given email address.

    Always returns success to avoid leaking which addresses are registered.
    In debug mode the response includes the reset_token directly.
    """
    try:
        result = await recovery_svc.request_recovery(db, str(body.email))
        return success_response("ACCOUNT_RECOVERY.REQUEST", result)
    except BastionError as e:
        return error_response("ACCOUNT_RECOVERY.REQUEST", e.code, e.message)


@router.post("/verify-code")
async def verify_recovery_code(
    body: VerifyRecoveryCodeParams,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Verify a recovery token belonging to the authenticated user."""
    try:
        result = await recovery_svc.verify_code(db, user.id, body.code)
        result = {"verified": result["verified"]}
        return success_response("ACCOUNT_RECOVERY.VERIFY_CODE", result)
    except BastionError as e:
        return error_response("ACCOUNT_RECOVERY.VERIFY_CODE", e.code, e.message)


@router.post("/reset-password")
async def reset_password(
    body: ResetPasswordParams,
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    """Reset the authenticated user's password after a successful recovery flow."""
    try:
        result = await recovery_svc.reset_password(db, user.id, body.new_password, body.code)
        return success_response("ACCOUNT_RECOVERY.RESET_PASSWORD", result)
    except BastionError as e:
        return error_response("ACCOUNT_RECOVERY.RESET_PASSWORD", e.code, e.message)
