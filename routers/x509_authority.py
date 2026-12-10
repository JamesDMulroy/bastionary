"""Sprint follow-up #28 — Wave 13 API mandate: x509_authority status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/x509-authority", tags=["x509_authority"])


@router.get("/status")
async def get_x509_authority_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("X509_AUTHORITY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
