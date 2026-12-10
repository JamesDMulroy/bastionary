"""Sprint follow-up #32 — Wave 17 API mandate: log_signing status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/log-signing", tags=["log_signing"])


@router.get("/status")
async def get_log_signing_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LOG_SIGNING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
