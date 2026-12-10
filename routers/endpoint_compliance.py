"""Sprint follow-up #25 — Wave 10 API mandate: endpoint_compliance status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/endpoint-compliance", tags=["endpoint_compliance"])


@router.get("/status")
async def get_endpoint_compliance_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ENDPOINT_COMPLIANCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
