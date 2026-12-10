"""REST routes for the product service.

Sprint follow-up #16 — thin read-only status surface backed by
`services.product` (product catalog primitives backing the apps and
downloads routers).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/product-service", tags=["product_service"])


@router.get("/status")
async def get_product_status(user: User = Depends(require_superadmin)):
    """Return product service status."""
    return success_response(
        "PRODUCT_SERVICE.STATUS",
        await build_service_status_payload("product"),
    )
