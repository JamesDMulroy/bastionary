"""Sprint follow-up #32 — Wave 17 API mandate: ueba_signature status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ueba-signature", tags=["ueba_signature"])


@router.get("/status")
async def get_ueba_signature_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("UEBA_SIGNATURE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
