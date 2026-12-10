"""Sprint follow-up #22 — Wave 7 API mandate: kyc_check status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/kyc-check", tags=["kyc_check"])


@router.get("/status")
async def get_kyc_check_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("KYC_CHECK.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
