"""Sprint follow-up #25 — Wave 10 API mandate: lifecycle_revoke status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/lifecycle-revoke", tags=["lifecycle_revoke"])


@router.get("/status")
async def get_lifecycle_revoke_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LIFECYCLE_REVOKE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
