"""Sprint follow-up #29 — Wave 14 API mandate: tls_pin_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/tls-pin-audit", tags=["tls_pin_audit"])


@router.get("/status")
async def get_tls_pin_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TLS_PIN_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
