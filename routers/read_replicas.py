"""REST routes for the read replicas service.

Read-only status surface exposing whether the read-replica router is
active and a shallow count of registered replicas. Backed by
`services.read_replicas`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/read-replicas", tags=["read_replicas"])


@router.get("/status")
async def get_read_replicas_status(user: User = Depends(require_superadmin)):
    """Return read replicas service health: active flag + replica count."""
    return success_response(
        "READ_REPLICAS.STATUS",
        await build_service_status_payload("read_replicas"),
    )
