"""Sprint follow-up #21 — Wave 6 API mandate: observability status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/observability", tags=["observability"])


@router.get("/status")
async def get_observability_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OBSERVABILITY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
