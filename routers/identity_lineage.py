"""Sprint follow-up #31 — Wave 16 API mandate: identity_lineage status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/identity-lineage", tags=["identity_lineage"])


@router.get("/status")
async def get_identity_lineage_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("IDENTITY_LINEAGE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
