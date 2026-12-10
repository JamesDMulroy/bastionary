"""REST routes for the cross-org collab service.

Sprint follow-up #14 - thin read-only status surface backed by
`services.cross_org_collab` (cross-organization collaboration helpers).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/cross-org-collab", tags=["cross_org_collab"])


@router.get("/status")
async def get_cross_org_collab_status(user: User = Depends(require_superadmin)):
    """Return cross-org collab status."""
    return success_response(
        "CROSS_ORG_COLLAB.STATUS",
        await build_service_status_payload("cross_org_collab"),
    )
