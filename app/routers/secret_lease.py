"""Sprint follow-up #21 — Wave 6 API mandate: secret_lease status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/secret-lease", tags=["secret_lease"])


@router.get("/status")
async def get_secret_lease_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SECRET_LEASE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
