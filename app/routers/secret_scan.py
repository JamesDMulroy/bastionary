"""Sprint follow-up #23 — Wave 8 API mandate: secret_scan status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/secret-scan", tags=["secret_scan"])


@router.get("/status")
async def get_secret_scan_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SECRET_SCAN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
