from fastapi import APIRouter, Depends, Query, Request

from database import get_db
from middleware.auth import require_user
from routers.keep_common import audit, keep_error, resolve_tenant
from services import keep_storage
from services.keep_names import KeepNameError, check_name
from services.keep_search import delete_doc, index_doc, search
from services.keep_storage import KeepError, KeepForbidden


router = APIRouter(prefix="/search", tags=["keep"])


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


@router.put("/{app}/{doc_id}")
async def search_index(
    app: str,
    doc_id: str,
    doc: dict,
    request: Request,
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, app, "write", "SEARCH_INDEX")
        await index_doc(db, tenant_id=tenant_id, app_name=app, doc_id=doc_id, doc=doc)
        await audit(
            db,
            request,
            "SEARCH_INDEX",
            user=user,
            result="ok",
            params={"tenant": tenant_id, "app": app, "doc_id": doc_id},
        )
        return {"ok": True}
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)


@router.delete("/{app}/{doc_id}")
async def search_delete(
    app: str,
    doc_id: str,
    request: Request,
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, app, "write", "SEARCH_DELETE")
        await delete_doc(db, tenant_id=tenant_id, app_name=app, doc_id=doc_id)
        await audit(
            db,
            request,
            "SEARCH_DELETE",
            user=user,
            result="ok",
            params={"tenant": tenant_id, "app": app, "doc_id": doc_id},
        )
        return {"ok": True}
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)


@router.get("/{app}")
async def search_get(
    app: str,
    request: Request,
    q: str = "",
    limit: int = Query(20, ge=1, le=100),
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, app, "read", "SEARCH_GET")
        return await search(db, tenant_id=tenant_id, app_name=app, q=q, limit=limit)
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)
