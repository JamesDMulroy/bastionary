"""Sprint follow-up #25 — Wave 10 API mandate: audit_export status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/audit-export", tags=["audit_export"])


@router.get("/status")
async def get_audit_export_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("AUDIT_EXPORT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
