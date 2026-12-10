"""Sprint follow-up #33 — Wave 18 API mandate: beacon_signature status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/beacon-signature", tags=["beacon_signature"])


@router.get("/status")
async def get_beacon_signature_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BEACON_SIGNATURE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
