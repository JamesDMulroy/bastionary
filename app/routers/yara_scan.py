"""Sprint follow-up #24 — Wave 9 API mandate: yara_scan status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/yara-scan", tags=["yara_scan"])


@router.get("/status")
async def get_yara_scan_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("YARA_SCAN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
