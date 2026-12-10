"""Sprint follow-up #31 — Wave 16 API mandate: lifecycle_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/lifecycle-audit", tags=["lifecycle_audit"])


@router.get("/status")
async def get_lifecycle_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LIFECYCLE_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
