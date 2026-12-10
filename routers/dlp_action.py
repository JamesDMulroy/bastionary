"""Sprint follow-up #29 — Wave 14 API mandate: dlp_action status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/dlp-action", tags=["dlp_action"])


@router.get("/status")
async def get_dlp_action_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DLP_ACTION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
