"""Sprint follow-up #32 — Wave 17 API mandate: capability_revoke status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/capability-revoke", tags=["capability_revoke"])


@router.get("/status")
async def get_capability_revoke_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CAPABILITY_REVOKE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
