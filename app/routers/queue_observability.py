"""Sprint follow-up #25 — Wave 10 API mandate: queue_observability status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/queue-observability", tags=["queue_observability"])


@router.get("/status")
async def get_queue_observability_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUEUE_OBSERVABILITY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
