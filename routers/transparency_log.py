"""Sprint follow-up #21 — Wave 6 API mandate: transparency_log status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/transparency-log", tags=["transparency_log"])


@router.get("/status")
async def get_transparency_log_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TRANSPARENCY_LOG.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
