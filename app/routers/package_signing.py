"""Sprint follow-up #22 — Wave 7 API mandate: package_signing status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/package-signing", tags=["package_signing"])


@router.get("/status")
async def get_package_signing_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PACKAGE_SIGNING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
