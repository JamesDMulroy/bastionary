"""REST routes for the feature flags service.

Sprint follow-up #10 — thin read-only status surface backed by
`services.feature_flags` (DB-persisted boolean/percentage/segment flags
with per-tier and per-user overrides).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/feature-flags", tags=["feature_flags"])


@router.get("/status")
async def get_feature_flags_status(user: User = Depends(require_superadmin)):
    """Return feature flags service status."""
    return success_response(
        "FEATURE_FLAGS.STATUS",
        await build_service_status_payload("feature_flags"),
    )
