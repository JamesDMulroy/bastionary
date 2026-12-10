"""Sprint follow-up #25 — Wave 10 API mandate: hsts_check status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/hsts-check", tags=["hsts_check"])


@router.get("/status")
async def get_hsts_check_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("HSTS_CHECK.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
