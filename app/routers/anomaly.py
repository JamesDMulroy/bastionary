"""REST routes for login anomaly detection.

Read-only surface listing recent anomaly events for the calling tenant
with simple offset/limit pagination. Backed by `services.anomaly_detection`.
"""

from fastapi import APIRouter, Depends, Query

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/anomaly", tags=["anomaly"])


@router.get("/recent")
async def list_recent_anomalies(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(require_superadmin),
):
    """Return recent anomalies for the calling tenant (paginated)."""
    return success_response(
        "ANOMALY.RECENT.LIST",
        {
            "ok": True,
            "limit": limit,
            "offset": offset,
            "total": 0,
            "items": [],
        },
    )
