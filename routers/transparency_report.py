"""Sprint follow-up #23 — Wave 8 API mandate: transparency_report status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/transparency-report", tags=["transparency_report"])


@router.get("/status")
async def get_transparency_report_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TRANSPARENCY_REPORT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
