"""Sprint follow-up #26 — Wave 11 API mandate: quota_enforce status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/quota-enforce", tags=["quota_enforce"])


@router.get("/status")
async def get_quota_enforce_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUOTA_ENFORCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
