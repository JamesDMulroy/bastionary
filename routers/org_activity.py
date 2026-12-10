"""REST routes for the organization activity service.

Read-only status surface exposing whether per-org activity timeline
tracking is active. Backed by `services.org_activity`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/org-activity", tags=["org_activity"])


@router.get("/status")
async def get_org_activity_status(user: User = Depends(require_superadmin)):
    """Return org activity service health: active flag + counters."""
    return success_response(
        "ORG_ACTIVITY.STATUS",
        await build_service_status_payload("org_activity"),
    )
