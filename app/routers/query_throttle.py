"""Sprint follow-up #24 — Wave 9 API mandate: query_throttle status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/query-throttle", tags=["query_throttle"])


@router.get("/status")
async def get_query_throttle_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUERY_THROTTLE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
