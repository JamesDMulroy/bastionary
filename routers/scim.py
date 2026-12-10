"""Standards-oriented SCIM v2 user routes with per-connection bearer auth."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi.security import HTTPAuthorizationCredentials

from database import get_db
from middleware.auth import _is_impersonation_payload, get_current_user
from models.user import User
from services.enterprise_connections import get_connection_for_scim_token
from services.scim import (
    ScimPatchRequest,
    ScimRequestContext,
    ScimUser,
    get_resource_types,
    get_schema_documents,
    get_service_provider_config,
    scim_create_user,
    scim_delete_user,
    scim_get_user,
    scim_list_users,
    scim_patch_user,
    scim_update_user,
)
from utils.errors import BastionError
from utils.security import decode_token

router = APIRouter(prefix="/scim/v2", tags=["scim"])


def _scim_error(detail: str, status_code: int, scim_type: str | None = None) -> JSONResponse:
    payload = {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
        "detail": detail,
        "status": str(status_code),
    }
    if scim_type:
        payload["scimType"] = scim_type
    return JSONResponse(status_code=status_code, content=payload)


async def require_scim_context(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ScimRequestContext:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="SCIM bearer token required")
    token = header.split(" ", 1)[1].strip()

    # A first-party token is accepted only through the normal authentication
    # path, so session revocation, expiry, account state and audience checks all
    # apply. Impersonation tokens never get directory-wide SCIM rights.
    payload = decode_token(token)
    if payload and payload.get("type") == "access" and not _is_impersonation_payload(payload):
        try:
            user = await get_current_user(
                request, HTTPAuthorizationCredentials(scheme="Bearer", credentials=token), db
            )
        except HTTPException:
            user = None
        if user and user.is_active and user.is_superadmin:
            return ScimRequestContext(is_superadmin=True)

    context = await get_connection_for_scim_token(db, token)
    if context:
        return ScimRequestContext(org_id=context.org_id, connection_id=context.connection_id, is_superadmin=False)
    raise HTTPException(status_code=401, detail="Invalid SCIM bearer token")


@router.get("/Users")
async def list_users(
    filter: str | None = Query(default=None),
    startIndex: int = Query(default=1, ge=1),
    count: int = Query(default=100, ge=1, le=200),
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_list_users(db, context=context, filter_str=filter, start_index=startIndex, count=count)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.post("/Users", status_code=status.HTTP_201_CREATED)
async def create_user(
    body: ScimUser,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_create_user(body, db, context=context)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.get("/Users/{user_id}")
async def get_user(
    user_id: str,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_get_user(user_id, db, context=context)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.put("/Users/{user_id}")
async def replace_user(
    user_id: str,
    body: ScimUser,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_update_user(user_id, body, db, context=context)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.patch("/Users/{user_id}")
async def patch_user(
    user_id: str,
    body: ScimPatchRequest,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_patch_user(user_id, body.Operations, db, context=context)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.delete("/Users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        deleted = await scim_delete_user(user_id, db, context=context)
        if not deleted:
            return _scim_error("User not found", 404)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.get("/ServiceProviderConfig")
async def service_provider_config(_: ScimRequestContext = Depends(require_scim_context)):
    return get_service_provider_config()


@router.get("/Schemas")
async def schemas(_: ScimRequestContext = Depends(require_scim_context)):
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": len(get_schema_documents()),
        "startIndex": 1,
        "itemsPerPage": len(get_schema_documents()),
        "Resources": get_schema_documents(),
    }


@router.get("/ResourceTypes")
async def resource_types(_: ScimRequestContext = Depends(require_scim_context)):
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": len(get_resource_types()),
        "startIndex": 1,
        "itemsPerPage": len(get_resource_types()),
        "Resources": get_resource_types(),
    }
