"""Sprint follow-up #30 — Wave 15 API mandate: yubikey_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/yubikey-attest", tags=["yubikey_attest"])


@router.get("/status")
async def get_yubikey_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("YUBIKEY_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
