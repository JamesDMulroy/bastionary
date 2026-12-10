"""Sprint follow-up #24 — Wave 9 API mandate: object_storage_acl status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/object-storage-acl", tags=["object_storage_acl"])


@router.get("/status")
async def get_object_storage_acl_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OBJECT_STORAGE_ACL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
