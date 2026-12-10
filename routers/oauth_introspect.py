"""REST routes for the oauth_introspect service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/oauth-introspect", tags=["oauth_introspect"])


@router.get("/status")
async def get_oauth_introspect_status(user: User = Depends(require_superadmin)):
    """Return oauth_introspect service status."""
    return success_response(
        "OAUTH_INTROSPECT.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
