"""REST routes for the URL org sync service.

Sprint follow-up #9 — thin read-only status surface backed by
`services.url_org_sync` (keeps URL-scoped org context aligned with the
authenticated session's active org).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/url-org-sync", tags=["url_org_sync"])


@router.get("/status")
async def get_url_org_sync_status(user: User = Depends(require_superadmin)):
    """Return URL org sync service status."""
    return success_response(
        "URL_ORG_SYNC.STATUS",
        await build_service_status_payload("url_org_sync"),
    )
