"""Sprint follow-up #25 — Wave 10 API mandate: virus_quarantine status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/virus-quarantine", tags=["virus_quarantine"])


@router.get("/status")
async def get_virus_quarantine_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VIRUS_QUARANTINE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
