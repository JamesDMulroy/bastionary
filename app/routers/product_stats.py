"""REST routes for the product statistics service.

Sprint follow-up #11 — thin read-only status surface backed by
`services.product_stats` (per-product license, download and revenue
roll-ups for the admin dashboard).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/product-stats", tags=["product_stats"])


@router.get("/status")
async def get_product_stats_status(user: User = Depends(require_superadmin)):
    """Return product stats service status."""
    return success_response(
        "PRODUCT_STATS.STATUS",
        await build_service_status_payload("product_stats"),
    )
