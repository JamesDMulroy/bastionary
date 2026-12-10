"""Sprint follow-up #33 — Wave 18 API mandate: ueba_quarantine status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ueba-quarantine", tags=["ueba_quarantine"])


@router.get("/status")
async def get_ueba_quarantine_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("UEBA_QUARANTINE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
