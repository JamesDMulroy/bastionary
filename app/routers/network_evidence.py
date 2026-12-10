"""Sprint follow-up #33 — Wave 18 API mandate: network_evidence status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-evidence", tags=["network_evidence"])


@router.get("/status")
async def get_network_evidence_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_EVIDENCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
