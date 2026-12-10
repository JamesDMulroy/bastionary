"""REST routes for the user import/export service.

Sprint follow-up #15 — thin read-only status surface backed by
`services.user_import_export` (bulk user CSV/JSON import and export
with validation and dry-run support).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/user-import-export", tags=["user_import_export"])


@router.get("/status")
async def get_user_import_export_status(user: User = Depends(require_superadmin)):
    """Return user import/export service status."""
    return success_response(
        "USER_IMPORT_EXPORT.STATUS",
        await build_service_status_payload("user_import_export"),
    )
