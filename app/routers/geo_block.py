"""REST routes for the geo_block service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/geo-block", tags=["geo_block"])


@router.get("/status")
async def get_geo_block_status(user: User = Depends(require_superadmin)):
    """Return geo_block service status."""
    return success_response(
        "GEO_BLOCK.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
