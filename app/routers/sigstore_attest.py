"""Sprint follow-up #23 — Wave 8 API mandate: sigstore_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/sigstore-attest", tags=["sigstore_attest"])


@router.get("/status")
async def get_sigstore_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SIGSTORE_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
