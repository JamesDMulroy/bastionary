"""Sprint follow-up #31 — Wave 16 API mandate: queue_signing status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/queue-signing", tags=["queue_signing"])


@router.get("/status")
async def get_queue_signing_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUEUE_SIGNING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
