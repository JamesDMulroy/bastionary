"""Sprint follow-up #27 — Wave 12 API mandate: traceability status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/traceability", tags=["traceability"])


@router.get("/status")
async def get_traceability_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TRACEABILITY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
