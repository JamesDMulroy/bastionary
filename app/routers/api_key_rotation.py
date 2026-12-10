"""REST routes for the API key rotation service.

Read-only status surface exposing whether the API key rotation scheduler
is active and a shallow count of tracked keys. Backed by
`services.api_key_rotation`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/api-key-rotation", tags=["api_key_rotation"])


@router.get("/status")
async def get_api_key_rotation_status(user: User = Depends(require_superadmin)):
    """Return API key rotation service health: active flag + tracked key count."""
    return success_response(
        "API_KEY_ROTATION.STATUS",
        await build_service_status_payload("api_key_rotation"),
    )
