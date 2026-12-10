"""Sprint follow-up #21 — Wave 6 API mandate: x509_pin status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/x509-pin", tags=["x509_pin"])


@router.get("/status")
async def get_x509_pin_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("X509_PIN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
