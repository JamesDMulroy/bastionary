"""Sprint follow-up #32 — Wave 17 API mandate: firmware_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/firmware-audit", tags=["firmware_audit"])


@router.get("/status")
async def get_firmware_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("FIRMWARE_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
