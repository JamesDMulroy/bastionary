"""Sprint follow-up #22 — Wave 7 API mandate: identity_federate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/identity-federate", tags=["identity_federate"])


@router.get("/status")
async def get_identity_federate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("IDENTITY_FEDERATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
