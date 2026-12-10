"""Sprint follow-up #32 — Wave 17 API mandate: queue_dlq_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/queue-dlq-audit", tags=["queue_dlq_audit"])


@router.get("/status")
async def get_queue_dlq_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUEUE_DLQ_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
