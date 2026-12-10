"""Sprint follow-up #27 — Wave 12 API mandate: jwks_cache status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/jwks-cache", tags=["jwks_cache"])


@router.get("/status")
async def get_jwks_cache_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("JWKS_CACHE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
