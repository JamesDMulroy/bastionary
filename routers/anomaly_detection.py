"""REST routes for the anomaly_detection service.

Sprint follow-up #16 — thin read-only status surface backed by
`services.anomaly_detection` (login-pattern outlier scoring distinct
from the higher-level anomaly router).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/anomaly-detection-service", tags=["anomaly_detection_service"])


@router.get("/status")
async def get_anomaly_detection_status(user: User = Depends(require_superadmin)):
    """Return anomaly_detection service status."""
    return success_response(
        "ANOMALY_DETECTION_SERVICE.STATUS",
        await build_service_status_payload("anomaly_detection"),
    )
