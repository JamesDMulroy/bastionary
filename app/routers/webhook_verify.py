"""Sprint follow-up #21 — Wave 6 API mandate: webhook_verify status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/webhook-verify", tags=["webhook_verify"])


@router.get("/status")
async def get_webhook_verify_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WEBHOOK_VERIFY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
