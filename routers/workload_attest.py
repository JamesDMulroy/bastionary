"""Sprint follow-up #21 — Wave 6 API mandate: workload_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/workload-attest", tags=["workload_attest"])


@router.get("/status")
async def get_workload_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WORKLOAD_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
