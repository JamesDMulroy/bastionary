"""User import/export routes — bulk CSV/JSON operations for admins."""

from fastapi import APIRouter, Depends, UploadFile, File
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import BastionError, ValidationError, error_response, success_response
import services.user_import_export as bulk_svc

router = APIRouter(prefix="/admin/users/bulk", tags=["admin", "users"])

# Max upload size: 5 MB
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


class JSONImport(BaseModel):
    users: list[dict]


@router.get("/export/csv")
async def export_users_csv(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    """Export all users as CSV. Requires superadmin."""
    try:
        csv_content = await bulk_svc.export_users_csv(db)
        return PlainTextResponse(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=users_export.csv"},
        )
    except BastionError as e:
        return error_response("USER.EXPORT_CSV", e.code, e.message)


@router.get("/export/json")
async def export_users_json(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    """Export all users as JSON. Requires superadmin."""
    try:
        users = await bulk_svc.export_users_json(db)
        return success_response("USER.EXPORT_JSON", {"users": users, "count": len(users)})
    except BastionError as e:
        return error_response("USER.EXPORT_JSON", e.code, e.message)


@router.post("/import/csv")
async def import_users_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    """Import users from a CSV file. Requires superadmin."""
    try:
        content = await file.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise ValidationError(f"File too large. Maximum size is {MAX_UPLOAD_BYTES // (1024*1024)} MB.")
        csv_text = content.decode("utf-8")
        result = await bulk_svc.import_users_csv(db, csv_text)
        return success_response("USER.IMPORT_CSV", result)
    except BastionError as e:
        return error_response("USER.IMPORT_CSV", e.code, e.message)


@router.post("/import/json")
async def import_users_json(
    body: JSONImport,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    """Import users from JSON array. Requires superadmin."""
    try:
        if len(body.users) > 10000:
            raise ValidationError("Maximum 10,000 users per import batch")
        result = await bulk_svc.import_users_json(db, body.users)
        return success_response("USER.IMPORT_JSON", result)
    except BastionError as e:
        return error_response("USER.IMPORT_JSON", e.code, e.message)
