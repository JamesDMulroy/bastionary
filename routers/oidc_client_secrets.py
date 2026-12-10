"""REST routes for the OIDC client secrets service.

Read-only status surface exposing whether OIDC client secret rotation
and storage is active. Backed by `services.oidc_client_secrets`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/oidc-client-secrets", tags=["oidc_client_secrets"])


@router.get("/status")
async def get_oidc_client_secrets_status(user: User = Depends(require_superadmin)):
    """Return OIDC client secrets service health: active flag + counters."""
    return success_response(
        "OIDC_CLIENT_SECRETS.STATUS",
        await build_service_status_payload("oidc_client_secrets"),
    )
