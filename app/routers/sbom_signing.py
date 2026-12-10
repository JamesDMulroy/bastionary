"""Sprint follow-up #30 — Wave 15 API mandate: sbom_signing status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/sbom-signing", tags=["sbom_signing"])


@router.get("/status")
async def get_sbom_signing_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SBOM_SIGNING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
