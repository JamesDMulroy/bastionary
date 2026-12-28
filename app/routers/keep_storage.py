from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response

from config import get_settings
from database import get_db
from middleware.auth import require_user, get_current_user
from services import keep_storage
from services.keep_names import KeepNameError, check_name
from services.keep_storage import (
    KeepError,
    KeepForbidden,
    KeepTooLarge,
)

from routers.keep_common import audit, keep_error, resolve_tenant


router = APIRouter(prefix="/storage", tags=["keep"])


async def _access(db, request, user, tenant_id, bucket, relation, action, *, tenant_wide=False):
    # "*" (the whole tenant) is the server's own value for the usage route, never a client's bucket.
    if not tenant_wide:
        # Validate first, so a refused request never writes an unchecked name to the audit log.
        check_name(bucket, field="bucket")
    try:
        await keep_storage.require_access(
            db,
            user_id=str(user.id),
            tenant_id=tenant_id,
            bucket=bucket,
            relation=relation,
        )
    except KeepForbidden as exc:
        await audit(
            db,
            request,
            action,
            user=user,
            result="denied",
            params={"tenant": tenant_id, "bucket": bucket},
            error=exc.message,
        )
        raise


def _content_type(request: Request) -> str | None:
    value = request.headers.get("content-type")
    if value is not None and (len(value) > 255 or "\r" in value or "\n" in value):
        raise KeepError("BAD_REQUEST", "invalid content type", 400)
    return value


@router.put("/{bucket}/{key:path}")
async def put_storage(
    bucket: str,
    key: str,
    request: Request,
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, bucket, "write", "PUT")
        content_type = _content_type(request)
        maximum = get_settings().keep_max_object_bytes
        content_length = request.headers.get("content-length")
        if content_length is not None and content_length.isdigit() and int(content_length) > maximum:
            raise KeepTooLarge("object exceeds maximum size")
        chunks = []
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if maximum is not None and size > maximum:
                raise KeepTooLarge("object exceeds maximum size")
            chunks.append(chunk)
        data = b"".join(chunks)
        row = await keep_storage.put_object(
            db,
            tenant_id=tenant_id,
            bucket=bucket,
            key=key,
            data=data,
            content_type=content_type,
            user_id=str(user.id),
        )
        await audit(
            db,
            request,
            "PUT",
            user=user,
            result="ok",
            params={"tenant": tenant_id, "bucket": bucket, "key": key, "size": len(data)},
        )
        return {"ok": True, "bucket": bucket, "key": key, "size": row.size_bytes}
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)


@router.get("/{bucket}/{key:path}")
async def get_storage(
    bucket: str,
    key: str,
    request: Request,
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, bucket, "read", "GET")
        row, data = await keep_storage.get_object(db, tenant_id=tenant_id, bucket=bucket, key=key)
        return Response(
            data,
            media_type=row.content_type,
            headers={
                "ETag": f'"{row.sha256}"',
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "sandbox",
                "Content-Disposition": "attachment",
            },
        )
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)


@router.delete("/{bucket}/{key:path}")
async def delete_storage(
    bucket: str,
    key: str,
    request: Request,
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, bucket, "write", "DELETE")
        await keep_storage.delete_object(db, tenant_id=tenant_id, bucket=bucket, key=key)
        await audit(
            db,
            request,
            "DELETE",
            user=user,
            result="ok",
            params={"tenant": tenant_id, "bucket": bucket, "key": key},
        )
        return {"ok": True}
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)


@router.get("/{bucket}")
async def list_storage(
    bucket: str,
    request: Request,
    prefix: str = "",
    limit: int = Query(100, ge=1, le=1000),
    cursor: str | None = None,
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, bucket, "read", "GET")
        rows, next_cursor = await keep_storage.list_objects(
            db, tenant_id=tenant_id, bucket=bucket, prefix=prefix, limit=limit, cursor=cursor
        )
        return {
            "items": [
                {
                    "key": row.key,
                    "size": row.size_bytes,
                    "content_type": row.content_type,
                    "updated_at": row.updated_at.isoformat(),
                }
                for row in rows
            ],
            "next_cursor": next_cursor,
        }
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)


@router.get("")
async def storage_usage(
    request: Request,
    tenant: str | None = Query(None),
    db=Depends(get_db),
    user=Depends(require_user),
):
    try:
        tenant_id = resolve_tenant(user, tenant)
        await _access(db, request, user, tenant_id, "*", "admin", "USAGE", tenant_wide=True)
        return await keep_storage.tenant_usage(db, tenant_id=tenant_id)
    except (KeepError, KeepNameError) as exc:
        return keep_error(exc)
