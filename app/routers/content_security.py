"""REST routes for the content_security service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/content-security", tags=["content_security"])


@router.get("/status")
async def get_content_security_status(user: User = Depends(require_superadmin)):
    """Return content_security service status."""
    return success_response(
        "CONTENT_SECURITY.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
