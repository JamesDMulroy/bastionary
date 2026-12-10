"""Sprint follow-up #22 — Wave 7 API mandate: observability_lake status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/observability-lake", tags=["observability_lake"])


@router.get("/status")
async def get_observability_lake_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OBSERVABILITY_LAKE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
