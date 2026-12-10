"""Sprint follow-up #21 — Wave 6 API mandate: rate_quota status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/rate-quota", tags=["rate_quota"])


@router.get("/status")
async def get_rate_quota_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RATE_QUOTA.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
