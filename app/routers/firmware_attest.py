"""Sprint follow-up #25 — Wave 10 API mandate: firmware_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/firmware-attest", tags=["firmware_attest"])


@router.get("/status")
async def get_firmware_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("FIRMWARE_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
