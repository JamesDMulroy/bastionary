"""Sprint follow-up #24 — Wave 9 API mandate: rasp_runtime status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/rasp-runtime", tags=["rasp_runtime"])


@router.get("/status")
async def get_rasp_runtime_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RASP_RUNTIME.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
