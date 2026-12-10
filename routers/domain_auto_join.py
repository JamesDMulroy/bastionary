"""REST routes for the domain auto-join service.

Read-only status surface exposing whether domain auto-join is active and
shallow counters for auto-joined users. Backed by
`services.domain_auto_join`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/domain-auto-join", tags=["domain_auto_join"])


@router.get("/status")
async def get_domain_auto_join_status(user: User = Depends(require_superadmin)):
    """Return domain auto-join service health: active flag + join counters."""
    return success_response(
        "DOMAIN_AUTO_JOIN.STATUS",
        await build_service_status_payload("domain_auto_join"),
    )
