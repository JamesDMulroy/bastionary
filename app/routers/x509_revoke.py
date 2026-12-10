"""Sprint follow-up #24 — Wave 9 API mandate: x509_revoke status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/x509-revoke", tags=["x509_revoke"])


@router.get("/status")
async def get_x509_revoke_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("X509_REVOKE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
