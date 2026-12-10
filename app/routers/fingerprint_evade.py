"""REST routes for the fingerprint_evade service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/fingerprint-evade", tags=["fingerprint_evade"])


@router.get("/status")
async def get_fingerprint_evade_status(user: User = Depends(require_superadmin)):
    """Return fingerprint_evade service status."""
    return success_response(
        "FINGERPRINT_EVADE.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
