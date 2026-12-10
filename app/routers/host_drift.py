"""Sprint follow-up #30 — Wave 15 API mandate: host_drift status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/host-drift", tags=["host_drift"])


@router.get("/status")
async def get_host_drift_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("HOST_DRIFT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
