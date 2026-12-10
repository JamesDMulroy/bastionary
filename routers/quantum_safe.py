"""Sprint follow-up #23 — Wave 8 API mandate: quantum_safe status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/quantum-safe", tags=["quantum_safe"])


@router.get("/status")
async def get_quantum_safe_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QUANTUM_SAFE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
