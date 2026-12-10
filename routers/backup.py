"""REST routes for the backup service.

Read-only status surface exposing whether scheduled backups are enabled
and last-run metadata (no archive contents). Backed by `services.backup`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/backup", tags=["backup"])


@router.get("/status")
async def get_backup_status(user: User = Depends(require_superadmin)):
    """Return backup service health: enabled flag + last-run metadata."""
    return success_response(
        "BACKUP.STATUS",
        await build_service_status_payload("backup"),
    )
