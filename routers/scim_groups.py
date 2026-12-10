"""SCIM v2 group routes using the same scoped bearer auth as user provisioning."""

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from routers.scim import _scim_error, require_scim_context
from services.scim import ScimRequestContext
from services.scim_groups import (
    ScimGroupPayload,
    ScimPatchOp,
    scim_create_group,
    scim_delete_group,
    scim_get_group,
    scim_list_groups,
    scim_patch_group,
    scim_replace_group,
)
from utils.errors import BastionError

router = APIRouter(prefix="/scim/v2", tags=["scim"])


@router.get("/Groups")
async def list_groups(
    filter: str | None = Query(default=None),
    startIndex: int = Query(default=1, ge=1),
    count: int = Query(default=100, ge=1, le=200),
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_list_groups(db, context=context, filter_str=filter, start_index=startIndex, count=count)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.post("/Groups", status_code=status.HTTP_201_CREATED)
async def create_group(
    body: ScimGroupPayload,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_create_group(body, db, context=context)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.get("/Groups/{group_id}")
async def get_group(
    group_id: str,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_get_group(group_id, db, context=context)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.put("/Groups/{group_id}")
async def replace_group(
    group_id: str,
    body: ScimGroupPayload,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_replace_group(group_id, body, db, context=context)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


class ScimGroupPatchBody(BaseModel):
    schemas: list[str] = Field(default_factory=lambda: ["urn:ietf:params:scim:api:messages:2.0:PatchOp"])
    Operations: list[ScimPatchOp]


@router.patch("/Groups/{group_id}")
async def patch_group(
    group_id: str,
    body: ScimGroupPatchBody,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await scim_patch_group(group_id, body.Operations, db, context=context)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)


@router.delete("/Groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
    group_id: str,
    context: ScimRequestContext = Depends(require_scim_context),
    db: AsyncSession = Depends(get_db),
):
    try:
        await scim_delete_group(group_id, db, context=context)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except BastionError as exc:
        return _scim_error(exc.message, exc.status)
