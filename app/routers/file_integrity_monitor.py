"""Sprint follow-up #24 — Wave 9 API mandate: file_integrity_monitor status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/file-integrity-monitor", tags=["file_integrity_monitor"])


@router.get("/status")
async def get_file_integrity_monitor_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("FILE_INTEGRITY_MONITOR.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
