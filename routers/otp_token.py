"""Sprint follow-up #27 — Wave 12 API mandate: otp_token status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/otp-token", tags=["otp_token"])


@router.get("/status")
async def get_otp_token_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OTP_TOKEN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
