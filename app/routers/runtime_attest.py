"""Sprint follow-up #31 — Wave 16 API mandate: runtime_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/runtime-attest", tags=["runtime_attest"])


@router.get("/status")
async def get_runtime_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RUNTIME_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
