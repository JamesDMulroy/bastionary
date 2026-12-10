"""Sprint follow-up #29 — Wave 14 API mandate: broker_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/broker-audit", tags=["broker_audit"])


@router.get("/status")
async def get_broker_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BROKER_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
