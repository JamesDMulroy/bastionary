"""REST routes for the csrf_guard service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/csrf-guard", tags=["csrf_guard"])


@router.get("/status")
async def get_csrf_guard_status(user: User = Depends(require_superadmin)):
    """Return csrf_guard service status."""
    return success_response(
        "CSRF_GUARD.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
