"""Sprint follow-up #25 — Wave 10 API mandate: exception_router status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/exception-router", tags=["exception_router"])


@router.get("/status")
async def get_exception_router_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("EXCEPTION_ROUTER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
