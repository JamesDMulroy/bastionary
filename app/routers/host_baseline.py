"""Sprint follow-up #26 — Wave 11 API mandate: host_baseline status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/host-baseline", tags=["host_baseline"])


@router.get("/status")
async def get_host_baseline_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("HOST_BASELINE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
