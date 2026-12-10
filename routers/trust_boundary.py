"""Sprint follow-up #21 — Wave 6 API mandate: trust_boundary status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/trust-boundary", tags=["trust_boundary"])


@router.get("/status")
async def get_trust_boundary_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TRUST_BOUNDARY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
