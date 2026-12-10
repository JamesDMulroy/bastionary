"""REST routes for the database administration service.

Sprint follow-up #11 — thin read-only status surface backed by
`services.db_admin` (DB status/migrate/backend-switch/export/import,
all destructive ops default to dry_run=True).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/db-admin", tags=["db_admin"])


@router.get("/status")
async def get_db_admin_status(user: User = Depends(require_superadmin)):
    """Return DB admin service status."""
    return success_response(
        "DB_ADMIN.STATUS",
        await build_service_status_payload("db_admin"),
    )
