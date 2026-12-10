"""Sprint follow-up #27 — Wave 12 API mandate: capability_admin status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/capability-admin", tags=["capability_admin"])


@router.get("/status")
async def get_capability_admin_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CAPABILITY_ADMIN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
