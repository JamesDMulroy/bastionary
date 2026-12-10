"""Sprint follow-up #28 — Wave 13 API mandate: host_isolate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/host-isolate", tags=["host_isolate"])


@router.get("/status")
async def get_host_isolate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("HOST_ISOLATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
