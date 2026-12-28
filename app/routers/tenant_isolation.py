"""Tenant isolation self-test REST route."""

import services.tenant_isolation as iso_svc
from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, internal_message, success_response

router = APIRouter(prefix="/admin/tenant", tags=["admin"])


@router.post("/verify-isolation")
async def verify_tenant_isolation(
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Run tenant isolation self-test. Creates temp users, validates cross-org data isolation, cleans up."""
    try:
        result = await iso_svc.run_isolation_test(db)
        return success_response("SYS.TENANT.VERIFY_ISOLATION", result)
    except BastionError as e:
        return error_response("SYS.TENANT.VERIFY_ISOLATION", e.code, e.message)
    except Exception as e:
        return error_response("SYS.TENANT.VERIFY_ISOLATION", "INTERNAL_ERROR", internal_message("SYS.TENANT.VERIFY_ISOLATION", e))
