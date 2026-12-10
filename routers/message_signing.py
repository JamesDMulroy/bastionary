"""Sprint follow-up #27 — Wave 12 API mandate: message_signing status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/message-signing", tags=["message_signing"])


@router.get("/status")
async def get_message_signing_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("MESSAGE_SIGNING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
