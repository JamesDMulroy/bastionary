"""Enterprise connection and portal routes for self-serve SSO/SCIM setup."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from schemas.enterprise import (
    EnterpriseAdminOverviewParams,
    EnterpriseCatalogListParams,
    EnterpriseConnectionCreateParams,
    EnterpriseConnectionGetParams,
    EnterpriseConnectionListParams,
    EnterpriseConnectionUpdateParams,
    EnterpriseScimRotateTokenParams,
)
from utils.errors import BastionError, error_response, success_response
import services.enterprise_connections as conn_svc

router = APIRouter(prefix="/enterprise", tags=["enterprise"])


@router.get("/catalog")
async def enterprise_catalog(
    type: str | None = Query(default=None),
    _user: User = Depends(require_superadmin),
):
    try:
        params = EnterpriseCatalogListParams(type=type)
        return success_response("ENTERPRISE.CATALOG.LIST", {"items": conn_svc.list_idp_catalog(params.type)})
    except BastionError as exc:
        return error_response("ENTERPRISE.CATALOG.LIST", exc.code, exc.message)


@router.get("/admin/overview")
async def enterprise_admin_overview(
    org_id: str,
    _user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        params = EnterpriseAdminOverviewParams(org_id=org_id)
        result = await conn_svc.get_admin_portal_overview(db, params.org_id)
        return success_response("ENTERPRISE.ADMIN.OVERVIEW", result)
    except BastionError as exc:
        return error_response("ENTERPRISE.ADMIN.OVERVIEW", exc.code, exc.message)


@router.post("/connections")
async def create_connection(
    body: EnterpriseConnectionCreateParams,
    _user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        config = dict(body.config)
        if body.metadata_url:
            config["metadata_url"] = body.metadata_url
        if body.issuer:
            config["issuer"] = body.issuer
        result = await conn_svc.create_connection(
            db,
            body.org_id,
            body.name,
            body.type,
            config,
            provider_key=body.provider_key,
            domains=body.domains,
            domain=body.domain,
            enabled=body.enabled,
            sso_enabled=body.sso_enabled,
            scim_enabled=body.scim_enabled,
            enforce_sso=body.enforce_sso,
        )
        return success_response("ENTERPRISE.CONNECTION.CREATE", result)
    except BastionError as exc:
        return error_response("ENTERPRISE.CONNECTION.CREATE", exc.code, exc.message)


@router.get("/connections")
async def list_connections(
    org_id: str,
    _user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        params = EnterpriseConnectionListParams(org_id=org_id)
        items = await conn_svc.list_connections(db, params.org_id)
        return success_response("ENTERPRISE.CONNECTION.LIST", {"connections": items, "total": len(items)})
    except BastionError as exc:
        return error_response("ENTERPRISE.CONNECTION.LIST", exc.code, exc.message)


@router.get("/connections/{connection_id}")
async def get_connection(
    connection_id: str,
    _user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        params = EnterpriseConnectionGetParams(connection_id=connection_id)
        return success_response("ENTERPRISE.CONNECTION.GET", await conn_svc.get_connection(db, params.connection_id))
    except BastionError as exc:
        return error_response("ENTERPRISE.CONNECTION.GET", exc.code, exc.message)


@router.put("/connections/{connection_id}")
async def update_connection(
    connection_id: str,
    body: EnterpriseConnectionUpdateParams,
    _user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        updates = body.model_dump(exclude_none=True)
        updates["connection_id"] = connection_id
        params = EnterpriseConnectionUpdateParams(**updates)
        payload = params.model_dump(exclude_none=True)
        payload.pop("connection_id", None)
        result = await conn_svc.update_connection(db, connection_id, payload)
        return success_response("ENTERPRISE.CONNECTION.UPDATE", result)
    except BastionError as exc:
        return error_response("ENTERPRISE.CONNECTION.UPDATE", exc.code, exc.message)


@router.delete("/connections/{connection_id}")
async def delete_connection(
    connection_id: str,
    _user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        params = EnterpriseConnectionGetParams(connection_id=connection_id)
        result = await conn_svc.delete_connection(db, params.connection_id)
        return success_response("ENTERPRISE.CONNECTION.DELETE", result)
    except BastionError as exc:
        return error_response("ENTERPRISE.CONNECTION.DELETE", exc.code, exc.message)


@router.post("/connections/{connection_id}/test")
async def test_connection(
    connection_id: str,
    _user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        params = EnterpriseConnectionGetParams(connection_id=connection_id)
        result = await conn_svc.test_connection(db, params.connection_id)
        return success_response("ENTERPRISE.CONNECTION.TEST", result)
    except BastionError as exc:
        return error_response("ENTERPRISE.CONNECTION.TEST", exc.code, exc.message)


@router.post("/connections/{connection_id}/scim-token")
async def rotate_scim_token(
    connection_id: str,
    _user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        params = EnterpriseScimRotateTokenParams(connection_id=connection_id)
        result = await conn_svc.rotate_scim_token(db, params.connection_id)
        return success_response("ENTERPRISE.SCIM.ROTATE_TOKEN", result)
    except BastionError as exc:
        return error_response("ENTERPRISE.SCIM.ROTATE_TOKEN", exc.code, exc.message)
