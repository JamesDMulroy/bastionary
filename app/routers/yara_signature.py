"""Sprint follow-up #31 — Wave 16 API mandate: yara_signature status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/yara-signature", tags=["yara_signature"])


@router.get("/status")
async def get_yara_signature_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("YARA_SIGNATURE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
