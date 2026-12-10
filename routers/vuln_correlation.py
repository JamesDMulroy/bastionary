"""Sprint follow-up #24 — Wave 9 API mandate: vuln_correlation status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vuln-correlation", tags=["vuln_correlation"])


@router.get("/status")
async def get_vuln_correlation_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VULN_CORRELATION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
