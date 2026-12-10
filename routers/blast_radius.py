"""REST routes for the blast_radius service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/blast-radius", tags=["blast_radius"])


@router.get("/status")
async def get_blast_radius_status(user: User = Depends(require_superadmin)):
    """Return blast_radius service status."""
    return success_response(
        "BLAST_RADIUS.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
