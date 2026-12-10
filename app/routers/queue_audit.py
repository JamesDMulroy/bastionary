"""Sprint follow-up #27 — Wave 12 API mandate: queue_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/queue-audit", tags=["queue_audit"])


@router.get("/status")
async def get_queue_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUEUE_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
