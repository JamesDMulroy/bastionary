"""LDAP/Active Directory routes with persistent per-org config management."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from schemas.enterprise import (
    LdapConfigCreateParams,
)
from utils.errors import BastionError, error_response, success_response
import services.ldap_auth as ldap_svc

router = APIRouter(prefix="/auth/ldap", tags=["auth", "ldap"])


class LdapLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=1, max_length=512)
    config_id: str | None = Field(default=None, max_length=36)
    org_id: str | None = Field(default=None, max_length=36)


class LdapConfigUpdateBody(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    vendor: str | None = Field(default=None, pattern="^(ldap|active_directory)$")
    host: str | None = Field(default=None, min_length=1, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    use_ssl: bool | None = None
    start_tls: bool | None = None
    bind_dn: str | None = Field(default=None, max_length=255)
    bind_password: str | None = Field(default=None, max_length=512)
    base_dn: str | None = Field(default=None, min_length=1, max_length=255)
    user_search_base: str | None = Field(default=None, max_length=255)
    user_filter: str | None = Field(default=None, min_length=1, max_length=255)
    attributes: dict[str, str] | None = None
    enabled: bool | None = None


class LdapSyncBody(BaseModel):
    limit: int = Field(default=25, ge=1, le=500)
    dry_run: bool = True


@router.post("/login")
async def ldap_login(body: LdapLoginRequest, db: AsyncSession = Depends(get_db)):
    try:
        result = await ldap_svc.authenticate(
            db,
            body.username,
            body.password,
            config_id=body.config_id,
            org_id=body.org_id,
        )
        if result.get("status") != "success":
            return error_response("AUTH.LDAP_LOGIN", "AUTH_ERROR", result.get("error", "Invalid LDAP credentials"))
        return success_response("AUTH.LDAP_LOGIN", result)
    except BastionError as exc:
        return error_response("AUTH.LDAP_LOGIN", exc.code, exc.message)


@router.post("/configs")
async def create_config(
    body: LdapConfigCreateParams,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await ldap_svc.create_config(db, **body.model_dump())
        return success_response("LDAP.CONFIG.CREATE", result)
    except BastionError as exc:
        return error_response("LDAP.CONFIG.CREATE", exc.code, exc.message)


@router.get("/configs")
async def list_configs(
    org_id: str,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await ldap_svc.list_configs(db, org_id)
        return success_response("LDAP.CONFIG.LIST", {"configs": result, "total": len(result)})
    except BastionError as exc:
        return error_response("LDAP.CONFIG.LIST", exc.code, exc.message)


@router.get("/configs/{config_id}")
async def get_config(
    config_id: str,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        return success_response("LDAP.CONFIG.GET", await ldap_svc.get_config(db, config_id))
    except BastionError as exc:
        return error_response("LDAP.CONFIG.GET", exc.code, exc.message)


@router.put("/configs/{config_id}")
async def update_config(
    config_id: str,
    body: LdapConfigUpdateBody,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        params = body.model_dump(exclude_none=True)
        params["config_id"] = config_id
        result = await ldap_svc.update_config(db, config_id, params)
        return success_response("LDAP.CONFIG.UPDATE", result)
    except BastionError as exc:
        return error_response("LDAP.CONFIG.UPDATE", exc.code, exc.message)


@router.delete("/configs/{config_id}")
async def delete_config(
    config_id: str,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        return success_response("LDAP.CONFIG.DELETE", await ldap_svc.delete_config(db, config_id))
    except BastionError as exc:
        return error_response("LDAP.CONFIG.DELETE", exc.code, exc.message)


@router.post("/configs/{config_id}/test")
async def test_connection(
    config_id: str,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        return success_response("LDAP.CONFIG.TEST", await ldap_svc.test_connection(db, config_id))
    except BastionError as exc:
        return error_response("LDAP.CONFIG.TEST", exc.code, exc.message)


@router.post("/configs/{config_id}/sync")
async def sync_directory(
    config_id: str,
    body: LdapSyncBody,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await ldap_svc.sync_directory_users(
            db,
            config_id,
            limit=body.limit,
            dry_run=body.dry_run,
        )
        return success_response("LDAP.SYNC", result)
    except BastionError as exc:
        return error_response("LDAP.SYNC", exc.code, exc.message)
