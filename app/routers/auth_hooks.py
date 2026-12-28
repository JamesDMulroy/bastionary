"""Auth hooks router — CRUD for pre/post-auth webhook hooks."""

from database import get_db
from fastapi import APIRouter, Depends, Query
from middleware.auth import require_superadmin
from models.user import User
from pydantic import BaseModel
from services.auth_hooks import (
    VALID_TRIGGERS,
    create_hook,
    delete_hook,
    execute_hooks,
    get_hook,
    list_hooks,
    update_hook,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, public_message, success_response

router = APIRouter(prefix="/auth-hooks", tags=["auth-hooks"])


class CreateHookRequest(BaseModel):
    name: str
    trigger: str
    url: str
    secret: str | None = None
    timeout_ms: int = 5000
    order: int = 0


class UpdateHookRequest(BaseModel):
    name: str | None = None
    trigger: str | None = None
    url: str | None = None
    secret: str | None = None
    enabled: bool | None = None
    timeout_ms: int | None = None
    order: int | None = None


class TestHookRequest(BaseModel):
    trigger: str = "post_login"
    payload: dict = {"event": "test", "user_id": "test-user"}


@router.get("")
async def list_auth_hooks(
    trigger: str | None = Query(None, description="Filter by trigger type"),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        hooks = await list_hooks(db, trigger=trigger)
        return success_response("AUTH_HOOKS.LIST", {
            "hooks": hooks,
            "valid_triggers": sorted(VALID_TRIGGERS),
        })
    except BastionError as e:
        return error_response("AUTH_HOOKS.LIST", e.code, e.message)


@router.post("")
async def create_auth_hook(
    body: CreateHookRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        hook = await create_hook(db, **body.model_dump())
        return success_response("AUTH_HOOKS.CREATE", hook)
    except ValueError as e:
        return error_response("AUTH_HOOKS.CREATE", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("AUTH_HOOKS.CREATE", e.code, e.message)


@router.get("/{hook_id}")
async def get_auth_hook(
    hook_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        hook = await get_hook(db, hook_id)
        if not hook:
            return error_response("AUTH_HOOKS.GET", "NOT_FOUND", f"Hook {hook_id} not found")
        return success_response("AUTH_HOOKS.GET", hook)
    except BastionError as e:
        return error_response("AUTH_HOOKS.GET", e.code, e.message)


@router.put("/{hook_id}")
async def update_auth_hook(
    hook_id: str,
    body: UpdateHookRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        hook = await update_hook(db, hook_id, **body.model_dump(exclude_none=True))
        if not hook:
            return error_response("AUTH_HOOKS.UPDATE", "NOT_FOUND", f"Hook {hook_id} not found")
        return success_response("AUTH_HOOKS.UPDATE", hook)
    except ValueError as e:
        return error_response("AUTH_HOOKS.UPDATE", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("AUTH_HOOKS.UPDATE", e.code, e.message)


@router.delete("/{hook_id}")
async def delete_auth_hook(
    hook_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        deleted = await delete_hook(db, hook_id)
        if not deleted:
            return error_response("AUTH_HOOKS.DELETE", "NOT_FOUND", f"Hook {hook_id} not found")
        return success_response("AUTH_HOOKS.DELETE", {"deleted": True})
    except BastionError as e:
        return error_response("AUTH_HOOKS.DELETE", e.code, e.message)


@router.post("/test")
async def test_auth_hooks(
    body: TestHookRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Fire all hooks for a trigger with a test payload."""
    try:
        result = await execute_hooks(db, body.trigger, body.payload)
        return success_response("AUTH_HOOKS.TEST", result)
    except BastionError as e:
        return error_response("AUTH_HOOKS.TEST", e.code, e.message)
