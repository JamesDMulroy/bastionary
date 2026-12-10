"""Sprint follow-up #22 — Wave 7 API mandate: ocsp_responder status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ocsp-responder", tags=["ocsp_responder"])


@router.get("/status")
async def get_ocsp_responder_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OCSP_RESPONDER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
