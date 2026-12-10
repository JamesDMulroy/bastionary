"""Sprint follow-up #31 — Wave 16 API mandate: mfa_challenge_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/mfa-challenge-audit", tags=["mfa_challenge_audit"])


@router.get("/status")
async def get_mfa_challenge_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("MFA_CHALLENGE_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
