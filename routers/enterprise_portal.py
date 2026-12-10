"""Enterprise admin portal routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from services import enterprise_portal as portal_svc
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/enterprise/portal", tags=["enterprise-portal"])


class BrandingUpdateRequest(BaseModel):
    logo_url: str | None = None
    favicon_url: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    company_name: str | None = None
    custom_css: str | None = None
    font_family: str | None = None


class ManagedLoginUpdateRequest(BaseModel):
    title: str | None = None
    subtitle: str | None = None
    logo_url: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    background_style: str | None = None
    font_family: str | None = None
    custom_css: str | None = None
    allowed_identity_providers: list[str] | None = None
    enable_password: bool | None = None
    enable_magic_link: bool | None = None
    enable_passkey: bool | None = None
    enable_email_otp: bool | None = None


@router.get("/{org_id}")
async def get_enterprise_portal(
    org_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await portal_svc.get_portal_overview(db, org_id)
        return success_response("ENTERPRISE.PORTAL.GET", result)
    except BastionError as e:
        return error_response("ENTERPRISE.PORTAL.GET", e.code, e.message)


@router.put("/{org_id}/branding")
async def update_enterprise_branding(
    org_id: str,
    body: BrandingUpdateRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await portal_svc.update_portal_branding(db, org_id, body.model_dump(exclude_none=True))
        await db.commit()
        return success_response("ENTERPRISE.PORTAL.BRANDING.UPDATE", result)
    except BastionError as e:
        return error_response("ENTERPRISE.PORTAL.BRANDING.UPDATE", e.code, e.message)


@router.get("/managed-login/{app_id}")
async def get_portal_managed_login(
    app_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        return success_response("ENTERPRISE.PORTAL.LOGIN.GET", await portal_svc.get_managed_login_page(db, app_id))
    except BastionError as e:
        return error_response("ENTERPRISE.PORTAL.LOGIN.GET", e.code, e.message)


@router.put("/managed-login/{app_id}")
async def update_portal_managed_login(
    app_id: str,
    body: ManagedLoginUpdateRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await portal_svc.update_managed_login_page(db, app_id, body.model_dump(exclude_none=True))
        await db.commit()
        return success_response("ENTERPRISE.PORTAL.LOGIN.UPDATE", result)
    except BastionError as e:
        return error_response("ENTERPRISE.PORTAL.LOGIN.UPDATE", e.code, e.message)
