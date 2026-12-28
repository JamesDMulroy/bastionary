"""SCIM 2.0 users implementation with scoped bearer-token support."""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from models.user import User
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import NotFoundError, ValidationError
from utils.security import hash_password

USER_SCHEMA = "urn:ietf:params:scim:schemas:core:2.0:User"
PATCH_SCHEMA = "urn:ietf:params:scim:api:messages:2.0:PatchOp"
LIST_SCHEMA = "urn:ietf:params:scim:api:messages:2.0:ListResponse"


@dataclass(slots=True)
class ScimRequestContext:
    org_id: str | None = None
    connection_id: str | None = None
    is_superadmin: bool = False


class ScimEmail(BaseModel):
    value: str
    type: str | None = "work"
    primary: bool | None = None


class ScimName(BaseModel):
    givenName: str | None = None
    familyName: str | None = None
    formatted: str | None = None


class ScimUser(BaseModel):
    schemas: list[str] = Field(default_factory=lambda: [USER_SCHEMA])
    id: str | None = None
    externalId: str | None = None
    userName: str
    name: ScimName | None = None
    emails: list[ScimEmail] = Field(default_factory=list)
    displayName: str | None = None
    active: bool = True


class ScimPatchOperation(BaseModel):
    op: str
    path: str | None = None
    value: dict | list | str | bool | int | float | None = None


class ScimPatchRequest(BaseModel):
    schemas: list[str] = Field(default_factory=lambda: [PATCH_SCHEMA])
    Operations: list[ScimPatchOperation]


def get_service_provider_config() -> dict[str, Any]:
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"],
        "patch": {"supported": True},
        "bulk": {"supported": False, "maxOperations": 0, "maxPayloadSize": 0},
        "filter": {"supported": True, "maxResults": 200},
        "changePassword": {"supported": False},
        "sort": {"supported": False},
        "etag": {"supported": False},
        "authenticationSchemes": [
            {
                "name": "OAuth Bearer Token",
                "description": "SCIM bearer token provisioned per enterprise connection",
                "type": "oauthbearertoken",
                "primary": True,
            }
        ],
    }


def get_schema_documents() -> list[dict[str, Any]]:
    return [
        {
            "id": USER_SCHEMA,
            "name": "User",
            "description": "SCIM core User",
            "attributes": [
                {"name": "userName", "type": "string", "required": True, "mutability": "readWrite"},
                {"name": "externalId", "type": "string", "required": False, "mutability": "readWrite"},
                {"name": "displayName", "type": "string", "required": False, "mutability": "readWrite"},
                {"name": "active", "type": "boolean", "required": False, "mutability": "readWrite"},
            ],
        }
    ]


def get_resource_types() -> list[dict[str, Any]]:
    return [
        {
            "id": "User",
            "name": "User",
            "endpoint": "/Users",
            "schema": USER_SCHEMA,
        },
        {
            "id": "Group",
            "name": "Group",
            "endpoint": "/Groups",
            "schema": "urn:ietf:params:scim:schemas:core:2.0:Group",
        },
    ]


def _user_meta(user: User) -> dict[str, Any]:
    metadata = dict(user.metadata_json or {})
    return dict(metadata.get("scim", {}))


def _set_user_meta(user: User, *, org_id: str | None, connection_id: str | None, external_id: str | None) -> None:
    metadata = dict(user.metadata_json or {})
    scim = dict(metadata.get("scim", {}))
    if org_id is not None:
        scim["org_id"] = org_id
    if connection_id is not None:
        scim["connection_id"] = connection_id
    if external_id is not None:
        scim["external_id"] = external_id
    scim["managed"] = True
    scim["last_synced_at"] = datetime.now(UTC).replace(tzinfo=None).isoformat()
    metadata["scim"] = scim
    user.metadata_json = metadata


def _scoped_user_matches(user: User, context: ScimRequestContext | None) -> bool:
    if context is None or context.is_superadmin:
        return True
    meta = _user_meta(user)
    return meta.get("org_id") == context.org_id and meta.get("connection_id") == context.connection_id


def _list_response(resources: list[dict[str, Any]], *, start_index: int, requested_count: int, total: int) -> dict[str, Any]:
    return {
        "schemas": [LIST_SCHEMA],
        "totalResults": total,
        "startIndex": start_index,
        "itemsPerPage": min(requested_count, len(resources)),
        "Resources": resources,
    }


def _extract_primary_email(payload: ScimUser) -> str:
    if payload.emails:
        for email in payload.emails:
            if email.primary:
                return email.value.strip().lower()
        return payload.emails[0].value.strip().lower()
    return payload.userName.strip().lower()


def _username_from_payload(payload: ScimUser, email: str) -> str:
    if payload.userName and "@" not in payload.userName:
        return payload.userName.strip()
    base = email.split("@")[0]
    return re.sub(r"[^a-zA-Z0-9._-]", "", base)[:48] or "scim-user"


async def _ensure_unique_username(db: AsyncSession, base_username: str, exclude_user_id: str | None = None) -> str:
    candidate = re.sub(r"[^a-zA-Z0-9._-]", "", base_username)[:48] or "scim-user"
    suffix = 0
    while True:
        current = candidate if suffix == 0 else f"{candidate}-{suffix}"
        result = await db.execute(select(User).where(User.username == current))
        existing = result.scalar_one_or_none()
        if existing is None or existing.id == exclude_user_id:
            return current
        suffix += 1


def _display_name_from_payload(payload: ScimUser, username: str) -> str:
    if payload.displayName:
        return payload.displayName
    if payload.name and payload.name.formatted:
        return payload.name.formatted
    if payload.name and payload.name.givenName and payload.name.familyName:
        return f"{payload.name.givenName} {payload.name.familyName}".strip()
    if payload.name and payload.name.givenName:
        return payload.name.givenName
    return username


def _serialize_user(user: User) -> dict[str, Any]:
    meta = _user_meta(user)
    updated_at = user.updated_at.isoformat() if user.updated_at else None
    return {
        "schemas": [USER_SCHEMA],
        "id": user.id,
        "externalId": meta.get("external_id"),
        "userName": user.email,
        "name": {"formatted": user.display_name or user.username, "givenName": user.display_name or user.username},
        "displayName": user.display_name or user.username,
        "emails": [{"value": user.email, "primary": True, "type": "work"}],
        "active": bool(user.is_active),
        "meta": {
            "resourceType": "User",
            "created": user.created_at.isoformat() if user.created_at else None,
            "lastModified": updated_at,
            "location": f"/scim/v2/Users/{user.id}",
            "version": f'W/"{updated_at}"' if updated_at else None,
        },
    }


_SCIM_ATTR = re.compile(r"[A-Za-z][\w.]*")


def _parse_filter(filter_str: str | None) -> tuple[str | None, str | None]:
    if not filter_str:
        return None, None
    # Split by hand: one pass, no backtracking on hostile input.
    parts = filter_str.strip().split(None, 2)
    if len(parts) == 3 and parts[1] == "eq":
        attr, value = parts[0], parts[2]
        value = value.removeprefix('"').removesuffix('"')
        if _SCIM_ATTR.fullmatch(attr) and value and '"' not in value:
            return attr, value
    raise ValidationError("Unsupported SCIM filter; only '<attr> eq <value>' is supported")


async def scim_list_users(
    db: AsyncSession,
    *,
    context: ScimRequestContext | None = None,
    filter_str: str | None = None,
    start_index: int = 1,
    count: int = 100,
) -> dict[str, Any]:
    result = await db.execute(select(User).order_by(User.created_at.asc()))
    # Exclude SCIM-deprovisioned users — a deleted resource must not reappear in queries (F8).
    users = [
        user for user in result.scalars().all()
        if _scoped_user_matches(user, context) and not _is_scim_deprovisioned(user)
    ]
    attr, value = _parse_filter(filter_str)
    if attr and value:
        lowered = value.lower()
        if attr == "userName":
            users = [user for user in users if user.email.lower() == lowered]
        elif attr == "externalId":
            users = [user for user in users if (_user_meta(user).get("external_id") or "").lower() == lowered]
        elif attr == "displayName":
            users = [user for user in users if (user.display_name or "").lower() == lowered]
        else:
            raise ValidationError(f"Unsupported user filter attribute '{attr}'")
    total = len(users)
    start = max(start_index - 1, 0)
    paged = users[start : start + count]
    return _list_response([_serialize_user(user) for user in paged], start_index=start_index, requested_count=count, total=total)


def _is_scim_deprovisioned(user: User) -> bool:
    """True if the user was removed via SCIM DELETE (deprovisioned_at set). This is
    distinct from a PATCH active=false (disabled but still retrievable): a SCIM
    DELETE must make the resource GET 404 / disappear from queries (NXT-36 F8)."""
    scim = (user.metadata_json or {}).get("scim") or {}
    return bool(scim.get("deprovisioned_at"))


async def scim_get_user(scim_id: str, db: AsyncSession, *, context: ScimRequestContext | None = None) -> dict[str, Any]:
    user = await db.get(User, scim_id)
    if not user or not _scoped_user_matches(user, context) or _is_scim_deprovisioned(user):
        # A SCIM-deleted (deprovisioned) resource must return 404, not the inactive row.
        raise NotFoundError("User", scim_id)
    return _serialize_user(user)


async def scim_create_user(scim_user: ScimUser, db: AsyncSession, *, context: ScimRequestContext | None = None) -> dict[str, Any]:
    email = _extract_primary_email(scim_user)
    external_id = scim_user.externalId

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user and context and not _scoped_user_matches(user, context):
        raise ValidationError("Email already exists outside this SCIM scope")

    if user is None:
        username = await _ensure_unique_username(db, _username_from_payload(scim_user, email))
        user = User(
            email=email,
            username=username,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            display_name=_display_name_from_payload(scim_user, username),
            is_active=scim_user.active,
            email_verified=True,
            metadata_json={},
        )
        db.add(user)
        await db.flush()
    else:
        user.display_name = _display_name_from_payload(scim_user, user.username)
        user.is_active = scim_user.active

    _set_user_meta(user, org_id=context.org_id if context else None, connection_id=context.connection_id if context else None, external_id=external_id)
    await db.flush()
    await db.refresh(user)
    return _serialize_user(user)


async def scim_update_user(scim_id: str, scim_user: ScimUser, db: AsyncSession, *, context: ScimRequestContext | None = None) -> dict[str, Any]:
    user = await db.get(User, scim_id)
    if not user or not _scoped_user_matches(user, context):
        raise NotFoundError("User", scim_id)

    user.email = _extract_primary_email(scim_user)
    user.username = await _ensure_unique_username(db, _username_from_payload(scim_user, user.email), exclude_user_id=user.id)
    user.display_name = _display_name_from_payload(scim_user, user.username)
    user.is_active = scim_user.active
    _set_user_meta(user, org_id=context.org_id if context else None, connection_id=context.connection_id if context else None, external_id=scim_user.externalId)
    await db.flush()
    await db.refresh(user)
    return _serialize_user(user)


async def scim_patch_user(
    scim_id: str,
    operations: list[ScimPatchOperation],
    db: AsyncSession,
    *,
    context: ScimRequestContext | None = None,
) -> dict[str, Any]:
    user = await db.get(User, scim_id)
    if not user or not _scoped_user_matches(user, context):
        raise NotFoundError("User", scim_id)

    current_meta = _user_meta(user)
    for operation in operations:
        op = operation.op.lower()
        path = (operation.path or "").strip()
        path_lower = path.lower()
        value = operation.value

        if op not in {"add", "replace", "remove"}:
            raise ValidationError(f"Unsupported PATCH op '{operation.op}'")

        if op == "remove" and path_lower == "active":
            user.is_active = False
            continue

        if path_lower in {"username", "username.value"}:
            new_email = str(value).strip().lower()
            user.email = new_email
            continue

        if path_lower.startswith("emails"):
            if isinstance(value, list) and value:
                first = value[0]
                user.email = str(first.get("value", user.email)).strip().lower() if isinstance(first, dict) else str(first).strip().lower()
            elif isinstance(value, dict):
                user.email = str(value.get("value", user.email)).strip().lower()
            elif isinstance(value, str):
                user.email = value.strip().lower()
            continue

        if path_lower == "displayname":
            user.display_name = str(value)
            continue

        if path_lower == "name" and isinstance(value, dict):
            user.display_name = value.get("formatted") or value.get("givenName") or user.display_name
            continue

        if path_lower == "active":
            user.is_active = bool(value)
            continue

        if path_lower == "externalid":
            _set_user_meta(user, org_id=context.org_id if context else None, connection_id=context.connection_id if context else None, external_id=str(value))
            current_meta = _user_meta(user)
            continue

        if not path_lower and isinstance(value, dict):
            if "active" in value:
                user.is_active = bool(value["active"])
            if "displayName" in value:
                user.display_name = str(value["displayName"])
            if "userName" in value:
                user.email = str(value["userName"]).strip().lower()
            if "externalId" in value:
                _set_user_meta(
                    user,
                    org_id=context.org_id if context else None,
                    connection_id=context.connection_id if context else None,
                    external_id=str(value["externalId"]),
                )

    user.username = await _ensure_unique_username(db, _username_from_payload(ScimUser(userName=user.email, externalId=current_meta.get("external_id")), user.email), exclude_user_id=user.id)
    await db.flush()
    await db.refresh(user)
    return _serialize_user(user)


async def scim_delete_user(scim_id: str, db: AsyncSession, *, context: ScimRequestContext | None = None) -> bool:
    user = await db.get(User, scim_id)
    if not user or not _scoped_user_matches(user, context):
        return False
    user.is_active = False
    metadata = dict(user.metadata_json or {})
    scim = dict(metadata.get("scim", {}))
    scim["deprovisioned_at"] = datetime.now(UTC).replace(tzinfo=None).isoformat()
    metadata["scim"] = scim
    user.metadata_json = metadata
    await db.flush()
    return True
