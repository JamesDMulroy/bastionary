"""REST routes for tenant branding configuration.

Exposes a read-only view of the calling tenant's branding (logo, colors,
theme, etc.). Backed by `services.branding`. Mutations live elsewhere
(admin/managed-login flows); this router is intentionally thin.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/branding", tags=["branding"])


@router.get("/config")
async def get_branding_config(user: User = Depends(require_superadmin)):
    """Return current tenant branding (logo, colors, theme)."""
    payload = await build_service_status_payload("branding")
    return success_response("BRANDING.CONFIG.GET", payload)
