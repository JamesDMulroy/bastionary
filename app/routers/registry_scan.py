"""Sprint follow-up #26 — Wave 11 API mandate: registry_scan status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/registry-scan", tags=["registry_scan"])


@router.get("/status")
async def get_registry_scan_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("REGISTRY_SCAN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
