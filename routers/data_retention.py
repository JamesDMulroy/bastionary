"""REST routes for the data retention service.

Read-only status surface exposing whether retention sweeps are active
and a shallow summary of configured retention windows. Backed by
`services.data_retention`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/data-retention", tags=["data_retention"])


@router.get("/status")
async def get_data_retention_status(user: User = Depends(require_superadmin)):
    """Return data retention service health: active flag + window summary."""
    return success_response(
        "DATA_RETENTION.STATUS",
        await build_service_status_payload("data_retention"),
    )
