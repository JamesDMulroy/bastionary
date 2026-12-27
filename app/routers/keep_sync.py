from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field

from database import get_db
from middleware.auth import require_user
from routers.keep_common import audit, keep_error, resolve_tenant
from services import keep_storage
from services.keep_names import KeepNameError, check_name
from services.keep_storage import KeepError, KeepForbidden
from services.keep_sync import push, since, state


router = APIRouter(prefix="/sync", tags=["keep"])


class SyncDeltaRequest(BaseModel):
    client_id: str = Field(min_length=1, max_length=128)
    deltas: list[dict]


async def _access(db, request, user, tenant_id, app, relation, action):
    check_name(app, field="app")
    try:
        await keep_storage.require_access(
            db,
            user_id=str(user.id),
            tenant_id=tenant_id,
            bucket=f"app:{app}",
            relation=relation,
        )
    except KeepForbidden as exc:
        await audit(
            db,
            request,
            action,
            user=user,
            result="denied",
            params={"tenant": tenant_id, "app": app},
            error=exc.message,
        )
        raise


@router.post("/{app}/delta")
async def sync_push(
    app: str,
    body: SyncDeltaRequest,
    request: Request,
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, app, "write", "SYNC_PUSH")
        result = await push(
            db,
            tenant_id=tenant_id,
            app_name=app,
            client_id=body.client_id,
            deltas=body.deltas,
        )
        await audit(
            db,
            request,
            "SYNC_PUSH",
            user=user,
            result="ok",
            params={
                "tenant": tenant_id,
                "app": app,
                "client_id": body.client_id,
                "count": len(body.deltas),
                "accepted": result["accepted"],
            },
        )
        return result
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)


@router.get("/{app}/since")
async def sync_since(
    app: str,
    request: Request,
    cursor: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, app, "read", "SYNC_SINCE")
        return await since(db, tenant_id=tenant_id, app_name=app, cursor=cursor, limit=limit)
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)


@router.get("/{app}/state")
async def sync_state(
    app: str,
    request: Request,
    entity_id: str | None = Query(None),
    after: str | None = Query(None),
    limit: int = Query(500, ge=1, le=1000),
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, app, "read", "SYNC_STATE")
        return await state(
            db, tenant_id=tenant_id, app_name=app, entity_id=entity_id, after=after, limit=limit
        )
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)
