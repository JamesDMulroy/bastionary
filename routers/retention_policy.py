"""Sprint follow-up #21 — Wave 6 API mandate: retention_policy status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/retention-policy", tags=["retention_policy"])


@router.get("/status")
async def get_retention_policy_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RETENTION_POLICY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
