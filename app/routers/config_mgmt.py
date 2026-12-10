"""Config management router — export/import full Bastionary configuration."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import BastionError, error_response, success_response
from services.config_manager import export_config, import_config

router = APIRouter(prefix="/config", tags=["config"])


class ImportConfigRequest(BaseModel):
    config: dict
    merge: bool = True  # If False, replaces rather than merges


@router.get("/export")
async def export_configuration(
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Export all configuration (roles, permissions, flags, products, webhooks, auth hooks)."""
    try:
        config = await export_config(db)
        return success_response("SYS.EXPORT_CONFIG", config)
    except BastionError as e:
        return error_response("SYS.EXPORT_CONFIG", e.code, e.message)


@router.post("/import")
async def import_configuration(
    body: ImportConfigRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Import configuration from a previously exported dict."""
    try:
        summary = await import_config(db, body.config, merge=body.merge)
        return success_response("SYS.IMPORT_CONFIG", summary)
    except BastionError as e:
        return error_response("SYS.IMPORT_CONFIG", e.code, e.message)
