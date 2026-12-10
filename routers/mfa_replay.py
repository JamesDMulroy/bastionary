"""REST routes for the mfa_replay service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/mfa-replay", tags=["mfa_replay"])


@router.get("/status")
async def get_mfa_replay_status(user: User = Depends(require_superadmin)):
    """Return mfa_replay service status."""
    return success_response(
        "MFA_REPLAY.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
