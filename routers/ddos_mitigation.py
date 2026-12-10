"""Sprint follow-up #28 — Wave 13 API mandate: ddos_mitigation status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ddos-mitigation", tags=["ddos_mitigation"])


@router.get("/status")
async def get_ddos_mitigation_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DDOS_MITIGATION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
