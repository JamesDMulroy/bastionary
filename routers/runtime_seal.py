"""Sprint follow-up #21 — Wave 6 API mandate: runtime_seal status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/runtime-seal", tags=["runtime_seal"])


@router.get("/status")
async def get_runtime_seal_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RUNTIME_SEAL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
