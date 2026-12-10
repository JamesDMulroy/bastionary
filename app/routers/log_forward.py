"""Sprint follow-up #26 — Wave 11 API mandate: log_forward status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/log-forward", tags=["log_forward"])


@router.get("/status")
async def get_log_forward_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LOG_FORWARD.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
