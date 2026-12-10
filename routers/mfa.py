"""REST MFA routes — setup, verify, challenge, recovery codes, disable."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_not_impersonating
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.mfa_service as mfa_svc


router = APIRouter(prefix="/mfa", tags=["mfa"])


# -- Schemas ------------------------------------------------------------------

class MfaCodeBody(BaseModel):
    code: str


class RecoveryCodeBody(BaseModel):
    code: str


# -- Endpoints ----------------------------------------------------------------

@router.post("/setup")
async def mfa_setup(
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    """Start MFA setup — generates TOTP secret, QR code URI, and device record."""
    try:
        result = await mfa_svc.setup_device(db, user)
        return success_response("MFA.SETUP", result)
    except BastionError as e:
        return error_response("MFA.SETUP", e.code, e.message)


@router.post("/verify")
async def mfa_verify(
    body: MfaCodeBody,
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    """Verify initial TOTP code to complete MFA setup. Returns recovery codes."""
    try:
        result = await mfa_svc.verify_device(db, user, body.code)
        return success_response("MFA.VERIFY", result)
    except BastionError as e:
        return error_response("MFA.VERIFY", e.code, e.message)


@router.post("/challenge")
async def mfa_challenge(
    body: MfaCodeBody,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Verify TOTP code during login (MFA challenge step)."""
    try:
        result = await mfa_svc.challenge_totp(db, user, body.code)
        return success_response("MFA.CHALLENGE", result)
    except BastionError as e:
        return error_response("MFA.CHALLENGE", e.code, e.message)


@router.get("/recovery-codes")
async def mfa_recovery_codes(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all recovery codes for the authenticated user."""
    try:
        codes = await mfa_svc.get_recovery_codes(db, user)
        return success_response("MFA.RECOVERY_CODES", {"codes": codes})
    except BastionError as e:
        return error_response("MFA.RECOVERY_CODES", e.code, e.message)


@router.post("/recovery")
async def mfa_recovery(
    body: RecoveryCodeBody,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Use a recovery code to bypass TOTP."""
    try:
        await mfa_svc.verify_recovery_code(db, user.id, body.code)
        return success_response("MFA.RECOVERY", {"verified": True})
    except BastionError as e:
        return error_response("MFA.RECOVERY", e.code, e.message)


@router.delete("/disable")
async def mfa_disable(
    body: MfaCodeBody,
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    """Disable MFA — requires valid TOTP code. Removes devices and recovery codes."""
    try:
        result = await mfa_svc.disable_device(db, user, body.code)
        return success_response("MFA.DISABLE", result)
    except BastionError as e:
        return error_response("MFA.DISABLE", e.code, e.message)


@router.post("/recovery-codes/regenerate")
async def mfa_regenerate_recovery_codes(
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    """Regenerate recovery codes — invalidates previous set. MFA must be enabled."""
    try:
        codes = await mfa_svc.regenerate_recovery_codes(db, user)
        return success_response("MFA.REGENERATE_CODES", {"codes": codes, "count": len(codes)})
    except BastionError as e:
        return error_response("MFA.REGENERATE_CODES", e.code, e.message)
