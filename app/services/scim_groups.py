"""SCIM 2.0 groups implementation scoped to enterprise SCIM connections."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.enterprise import ScimGroup
from models.user import User
from services.scim import LIST_SCHEMA, ScimRequestContext
from utils.errors import ConflictError, NotFoundError, ValidationError


GROUP_SCHEMA = "urn:ietf:params:scim:schemas:core:2.0:Group"


class ScimMemberRef(BaseModel):
    value: str
    display: str | None = None
    type: str = "User"


class ScimGroupPayload(BaseModel):
    schemas: list[str] = Field(default_factory=lambda: [GROUP_SCHEMA])
    displayName: str
    externalId: str | None = None
    members: list[ScimMemberRef] = Field(default_factory=list)


class ScimPatchOp(BaseModel):
    op: str
    path: str | None = None
    value: Any = None


def _scope_matches(group: ScimGroup, context: ScimRequestContext | None) -> bool:
    if context is None or context.is_superadmin:
        return True
    return group.org_id == context.org_id and group.connection_id == context.connection_id


def _group_to_scim(group: ScimGroup) -> dict[str, Any]:
    updated = group.updated_at.isoformat() if group.updated_at else None
    return {
        "schemas": [GROUP_SCHEMA],
        "id": group.id,
        "displayName": group.display_name,
        "externalId": group.external_id,
        "members": [
            {
                "value": member.id,
                "display": member.display_name or member.email,
                "type": "User",
            }
            for member in (group.members or [])
        ],
        "meta": {
            "resourceType": "Group",
            "created": group.created_at.isoformat() if group.created_at else None,
            "lastModified": updated,
            "location": f"/scim/v2/Groups/{group.id}",
            "version": f'W/"{updated}"' if updated else None,
        },
    }


def _list_response(resources: list[dict[str, Any]], *, start_index: int, requested_count: int, total: int) -> dict[str, Any]:
    return {
        "schemas": [LIST_SCHEMA],
        "totalResults": total,
        "startIndex": start_index,
        "itemsPerPage": min(requested_count, len(resources)),
        "Resources": resources,
    }


async def _get_group(db: AsyncSession, group_id: str, *, context: ScimRequestContext | None = None) -> ScimGroup:
    result = await db.execute(
        select(ScimGroup)
        .options(selectinload(ScimGroup.members))
        .where(ScimGroup.id == group_id)
    )
    group = result.scalar_one_or_none()
    if not group or not _scope_matches(group, context):
        raise NotFoundError("Group", group_id)
    return group


async def _resolve_members(db: AsyncSession, user_ids: list[str], *, context: ScimRequestContext | None = None) -> list[User]:
    if not user_ids:
        return []
    result = await db.execute(select(User).where(User.id.in_(user_ids)))
    users = list(result.scalars().all())
    if context is None or context.is_superadmin:
        return users
    valid = []
    for user in users:
        scim = dict((user.metadata_json or {}).get("scim", {}))
        if scim.get("org_id") == context.org_id and scim.get("connection_id") == context.connection_id:
            valid.append(user)
    return valid


def _extract_member_ids(value: Any) -> list[str]:
    if isinstance(value, list):
        ids = []
        for item in value:
            if isinstance(item, dict) and item.get("value"):
                ids.append(str(item["value"]))
            elif isinstance(item, str):
                ids.append(item)
        return ids
    if isinstance(value, dict) and value.get("value"):
        return [str(value["value"])]
    return []


async def scim_list_groups(
    db: AsyncSession,
    *,
    context: ScimRequestContext | None = None,
    filter_str: str | None = None,
    start_index: int = 1,
    count: int = 100,
) -> dict[str, Any]:
    result = await db.execute(select(ScimGroup).options(selectinload(ScimGroup.members)).order_by(ScimGroup.display_name.asc()))
    groups = [group for group in result.scalars().all() if _scope_matches(group, context)]
    if filter_str:
        value = filter_str.replace('displayName eq "', "").replace('"', "").strip()
        groups = [group for group in groups if group.display_name.lower() == value.lower()]
    total = len(groups)
    start = max(start_index - 1, 0)
    paged = groups[start : start + count]
    return _list_response([_group_to_scim(group) for group in paged], start_index=start_index, requested_count=count, total=total)


async def scim_get_group(group_id: str, db: AsyncSession, *, context: ScimRequestContext | None = None) -> dict[str, Any]:
    group = await _get_group(db, group_id, context=context)
    return _group_to_scim(group)


async def scim_create_group(payload: ScimGroupPayload, db: AsyncSession, *, context: ScimRequestContext | None = None) -> dict[str, Any]:
    result = await db.execute(select(ScimGroup).where(ScimGroup.display_name == payload.displayName))
    existing = result.scalar_one_or_none()
    if existing and _scope_matches(existing, context):
        raise ConflictError(f"Group '{payload.displayName}' already exists")

    group = ScimGroup(
        org_id=context.org_id if context else None,
        connection_id=context.connection_id if context else None,
        display_name=payload.displayName,
        external_id=payload.externalId,
    )
    db.add(group)
    await db.flush()
    group.members = await _resolve_members(db, [member.value for member in payload.members], context=context)
    await db.flush()
    await db.refresh(group)
    return _group_to_scim(group)


async def scim_replace_group(group_id: str, payload: ScimGroupPayload, db: AsyncSession, *, context: ScimRequestContext | None = None) -> dict[str, Any]:
    group = await _get_group(db, group_id, context=context)
    group.display_name = payload.displayName
    group.external_id = payload.externalId
    group.members = await _resolve_members(db, [member.value for member in payload.members], context=context)
    await db.flush()
    await db.refresh(group)
    return _group_to_scim(group)


async def scim_patch_group(group_id: str, operations: list[ScimPatchOp], db: AsyncSession, *, context: ScimRequestContext | None = None) -> dict[str, Any]:
    group = await _get_group(db, group_id, context=context)
    current_ids = {member.id for member in group.members}

    for operation in operations:
        op = operation.op.lower()
        path = (operation.path or "").lower()
        if op not in {"add", "replace", "remove"}:
            raise ValidationError(f"Unsupported PATCH op '{operation.op}'")

        if path in {"members", ""} and op == "add":
            current_ids |= set(_extract_member_ids(operation.value))
        elif path in {"members", ""} and op == "remove":
            current_ids -= set(_extract_member_ids(operation.value))
        elif path == "members" and op == "replace":
            current_ids = set(_extract_member_ids(operation.value))
        elif path == "displayname":
            group.display_name = str(operation.value)
        elif not path and isinstance(operation.value, dict):
            if "displayName" in operation.value:
                group.display_name = str(operation.value["displayName"])
            if "members" in operation.value:
                current_ids = set(_extract_member_ids(operation.value["members"]))

    group.members = await _resolve_members(db, sorted(current_ids), context=context)
    await db.flush()
    await db.refresh(group)
    return _group_to_scim(group)


async def scim_delete_group(group_id: str, db: AsyncSession, *, context: ScimRequestContext | None = None) -> bool:
    group = await _get_group(db, group_id, context=context)
    await db.delete(group)
    await db.flush()
    return True
