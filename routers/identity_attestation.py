"""Sprint follow-up #30 — Wave 15 API mandate: identity_attestation status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/identity-attestation", tags=["identity_attestation"])


@router.get("/status")
async def get_identity_attestation_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("IDENTITY_ATTESTATION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
