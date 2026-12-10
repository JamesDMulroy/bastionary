"""Sprint follow-up #23 — Wave 8 API mandate: usb_blocker status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/usb-blocker", tags=["usb_blocker"])


@router.get("/status")
async def get_usb_blocker_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("USB_BLOCKER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
