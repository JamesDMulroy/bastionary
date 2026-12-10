"""Sprint follow-up #23 — Wave 8 API mandate: runtime_appsec status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/runtime-appsec", tags=["runtime_appsec"])


@router.get("/status")
async def get_runtime_appsec_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RUNTIME_APPSEC.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
