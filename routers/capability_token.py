"""REST routes for the capability_token service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/capability-token", tags=["capability_token"])


@router.get("/status")
async def get_capability_token_status(user: User = Depends(require_superadmin)):
    """Return capability_token service status."""
    return success_response(
        "CAPABILITY_TOKEN.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
