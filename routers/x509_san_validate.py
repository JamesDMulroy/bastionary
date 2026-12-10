"""Sprint follow-up #30 — Wave 15 API mandate: x509_san_validate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/x509-san-validate", tags=["x509_san_validate"])


@router.get("/status")
async def get_x509_san_validate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("X509_SAN_VALIDATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
