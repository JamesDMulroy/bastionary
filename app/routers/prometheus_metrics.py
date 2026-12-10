"""REST routes for the Prometheus metrics registry.

Read-only status surface reporting whether the in-process counter /
gauge registry is populated. The actual /metrics scrape endpoint is
served separately. Backed by `services.prometheus_metrics`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/prometheus-metrics", tags=["prometheus_metrics"])


@router.get("/status")
async def get_prometheus_metrics_status(user: User = Depends(require_superadmin)):
    """Return prometheus metrics registry health: counter + gauge counts."""
    return success_response(
        "PROMETHEUS_METRICS.STATUS",
        await build_service_status_payload("prometheus_metrics"),
    )
