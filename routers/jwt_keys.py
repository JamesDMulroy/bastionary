"""REST routes for the JWT signing-key service.

Read-only status surface exposing key counts and last-rotation timestamp.
Public-key material belongs on `/.well-known/jwks.json`; this endpoint
exposes only operational metadata. Backed by `services.jwt_keys`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/jwt-keys", tags=["jwt_keys"])


@router.get("/status")
async def get_jwt_keys_status(user: User = Depends(require_superadmin)):
    """Return JWT key health: counts + last rotation. Never returns secrets."""
    return success_response(
        "JWT_KEYS.STATUS",
        await build_service_status_payload("jwt_keys"),
    )
