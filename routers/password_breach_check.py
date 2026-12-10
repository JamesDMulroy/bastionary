"""Sprint follow-up #31 — Wave 16 API mandate: password_breach_check status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/password-breach-check", tags=["password_breach_check"])


@router.get("/status")
async def get_password_breach_check_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PASSWORD_BREACH_CHECK.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
