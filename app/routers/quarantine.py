"""Sprint follow-up #21 — Wave 6 API mandate: quarantine status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/quarantine", tags=["quarantine"])


@router.get("/status")
async def get_quarantine_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUARANTINE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
