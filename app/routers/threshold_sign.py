"""Sprint follow-up #21 — Wave 6 API mandate: threshold_sign status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/threshold-sign", tags=["threshold_sign"])


@router.get("/status")
async def get_threshold_sign_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("THRESHOLD_SIGN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
