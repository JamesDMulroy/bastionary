"""REST routes for the data retention service.

Sprint follow-up #19 — thin read-only status surface backed by
`services.data_retention` (purge schedules and retention policy enforcement).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/data-retention-service", tags=["data_retention_service"])


@router.get("/status")
async def get_data_retention_service_status(user: User = Depends(require_superadmin)):
    """Return data retention service status."""
    return success_response(
        "DATA_RETENTION_SERVICE.STATUS",
        await build_service_status_payload("data_retention"),
    )
