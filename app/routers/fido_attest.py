"""Sprint follow-up #22 — Wave 7 API mandate: fido_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/fido-attest", tags=["fido_attest"])


@router.get("/status")
async def get_fido_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("FIDO_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
