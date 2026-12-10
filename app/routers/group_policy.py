"""Sprint follow-up #24 — Wave 9 API mandate: group_policy status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/group-policy", tags=["group_policy"])


@router.get("/status")
async def get_group_policy_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("GROUP_POLICY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
