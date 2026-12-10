"""REST routes for the infrastructure manager service.

Sprint follow-up #10 — thin read-only status surface backed by
`services.infra_manager` (CERT.* and NETWORK.* namespace operations:
TLS certificate issuance/renewal and virtual network namespaces).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/infra-manager", tags=["infra_manager"])


@router.get("/status")
async def get_infra_manager_status(user: User = Depends(require_superadmin)):
    """Return infrastructure manager service status."""
    return success_response(
        "INFRA_MANAGER.STATUS",
        await build_service_status_payload("infra_manager"),
    )
