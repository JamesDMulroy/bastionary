"""Sprint follow-up #32 — Wave 17 API mandate: kms_proxy status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/kms-proxy", tags=["kms_proxy"])


@router.get("/status")
async def get_kms_proxy_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("KMS_PROXY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
