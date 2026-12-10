"""REST routes for the gateway_metric service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/gateway-metric", tags=["gateway_metric"])


@router.get("/status")
async def get_gateway_metric_status(user: User = Depends(require_superadmin)):
    """Return gateway_metric service status."""
    return success_response(
        "GATEWAY_METRIC.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
