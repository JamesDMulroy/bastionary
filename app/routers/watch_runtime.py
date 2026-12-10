"""Sprint follow-up #28 — Wave 13 API mandate: watch_runtime status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/watch-runtime", tags=["watch_runtime"])


@router.get("/status")
async def get_watch_runtime_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WATCH_RUNTIME.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
