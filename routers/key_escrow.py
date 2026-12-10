"""Sprint follow-up #25 — Wave 10 API mandate: key_escrow status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/key-escrow", tags=["key_escrow"])


@router.get("/status")
async def get_key_escrow_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("KEY_ESCROW.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
