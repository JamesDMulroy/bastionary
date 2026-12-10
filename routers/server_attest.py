"""Sprint follow-up #23 — Wave 8 API mandate: server_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/server-attest", tags=["server_attest"])


@router.get("/status")
async def get_server_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SERVER_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
