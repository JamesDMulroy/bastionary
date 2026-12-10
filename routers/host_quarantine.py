"""Sprint follow-up #32 — Wave 17 API mandate: host_quarantine status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/host-quarantine", tags=["host_quarantine"])


@router.get("/status")
async def get_host_quarantine_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("HOST_QUARANTINE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
