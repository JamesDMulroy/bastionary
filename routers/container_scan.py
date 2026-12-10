"""Sprint follow-up #22 — Wave 7 API mandate: container_scan status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/container-scan", tags=["container_scan"])


@router.get("/status")
async def get_container_scan_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CONTAINER_SCAN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
