"""REST routes for the SMS MFA service.

Sprint follow-up #11 — thin read-only status surface backed by
`services.sms_mfa` (Twilio-backed OTP send/verify with in-process
fallback for dev/test; codes stored in user metadata with TTL).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/sms-mfa", tags=["sms_mfa"])


@router.get("/status")
async def get_sms_mfa_status(user: User = Depends(require_superadmin)):
    """Return SMS MFA service status."""
    return success_response(
        "SMS_MFA.STATUS",
        await build_service_status_payload("sms_mfa"),
    )
