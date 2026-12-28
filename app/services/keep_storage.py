"""Keep object storage backend and tenant-scoped object operations."""

import asyncio
import hashlib
import logging
import os
import tempfile
import uuid
from pathlib import Path

from models.keep import KeepObject, KeepSearchDoc, KeepSyncDelta
from sqlalchemy import func, select, text

from config import get_settings
from services import fga_service
from services.keep_names import check_key, check_name, check_tenant_id

logger = logging.getLogger(__name__)


class KeepError(Exception):
    def __init__(self, code, message, status):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


class KeepTooLarge(KeepError):
    def __init__(self, message):
        super().__init__("TOO_LARGE", message, 413)


class KeepQuotaExceeded(KeepError):
    def __init__(self, message):
        super().__init__("QUOTA_EXCEEDED", message, 429)


class KeepForbidden(KeepError):
    def __init__(self, message):
        super().__init__("FORBIDDEN", message, 403)


class KeepNotFound(KeepError):
    def __init__(self, message):
        super().__init__("NOT_FOUND", message, 404)


class LocalBackend:
    def __init__(self, root):
        self.root = Path(root)

    def _file(self, path: str) -> Path:
        root = self.root.resolve()
        base = os.path.realpath(root)
        joined = os.path.normpath(os.path.join(base, path))
        if not joined.startswith(base + os.sep):
            raise AssertionError("storage path escapes backend root")
        target = Path(joined).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            raise AssertionError("storage path escapes backend root")
        return target

    @staticmethod
    def _put_file(target: Path, data: bytes) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=".keep-", dir=target.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(temp_name, target)
        except BaseException:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass
            raise

    async def put(self, path: str, data: bytes) -> None:
        await asyncio.to_thread(self._put_file, self._file(path), data)

    async def get(self, path: str) -> bytes | None:
        target = self._file(path)

        def read() -> bytes | None:
            try:
                return target.read_bytes()
            except FileNotFoundError:
                return None

        return await asyncio.to_thread(read)

    async def delete(self, path: str) -> None:
        target = self._file(path)

        def remove() -> None:
            try:
                target.unlink()
            except FileNotFoundError:
                pass

        await asyncio.to_thread(remove)


async def tenant_lock(db, tenant_id) -> None:
    """Serialise one tenant's quota-checked writes until the transaction ends.

    On PostgreSQL this is a transaction-scoped advisory lock, so two workers
    cannot both pass a quota check and then both write. SQLite already
    serialises writers, so nothing is needed there.
    """
    bind = db.get_bind()
    if bind.dialect.name == "postgresql":
        await db.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"keep:{tenant_id}"}
        )


async def _tenant_sum(db, column, tenant_column, tenant_id) -> int:
    total = await db.scalar(
        select(func.coalesce(func.sum(column), 0)).where(tenant_column == tenant_id)
    )
    return int(total or 0)


async def tenant_bytes(db, tenant_id) -> dict:
    """Bytes a tenant stores, by kind: objects, sync payloads, search docs."""
    return {
        "objects": await _tenant_sum(db, KeepObject.size_bytes, KeepObject.tenant_id, tenant_id),
        "sync": await _tenant_sum(db, KeepSyncDelta.payload_bytes, KeepSyncDelta.tenant_id, tenant_id),
        "search": await _tenant_sum(db, KeepSearchDoc.size_bytes, KeepSearchDoc.tenant_id, tenant_id),
    }


async def check_quota(db, tenant_id, *, adding: int, freeing: int = 0) -> None:
    """Lock the tenant, then refuse the write if it would pass the quota.

    The quota covers everything the tenant stores, so sync deltas and search
    documents cannot be used to store data without limit.
    """
    await tenant_lock(db, tenant_id)
    quota = get_settings().keep_storage_quota_bytes
    if quota <= 0:
        return
    used = sum((await tenant_bytes(db, tenant_id)).values()) - freeing
    if used + adding > quota:
        raise KeepQuotaExceeded("tenant storage quota exceeded")


def get_backend() -> LocalBackend:
    return LocalBackend(get_settings().keep_storage_dir)


def storage_path(tenant_id, bucket, key, version=None) -> str:
    """Each write gets its own file, so a failed commit never clobbers the old one."""
    digest = hashlib.sha256((bucket + "\x00" + key).encode()).hexdigest()
    # 36 + 1 + 64 + 1 + 16 = 118, inside the 128-character column.
    return f"{tenant_id}/{digest}.{version or uuid.uuid4().hex[:16]}"


RANKS = ("read", "write", "admin")


async def can_access(db, *, user_id, tenant_id, bucket, relation) -> bool:
    if user_id == tenant_id:
        return True
    try:
        start = RANKS.index(relation)
    except ValueError:
        return False
    for rank in RANKS[start:]:
        for object_id in (bucket, "*"):
            if await fga_service.check(
                db,
                namespace=f"keep:{tenant_id}",
                object_type="keep_bucket",
                object_id=object_id,
                relation=rank,
                subject_type="user",
                subject_id=user_id,
            ):
                return True
    return False


async def require_access(db, *, user_id, tenant_id, bucket, relation) -> None:
    if not await can_access(
        db, user_id=user_id, tenant_id=tenant_id, bucket=bucket, relation=relation
    ):
        raise KeepForbidden("access denied")


async def put_object(
    db,
    *,
    tenant_id,
    bucket,
    key,
    data: bytes,
    content_type: str | None,
    user_id,
    backend=None,
) -> KeepObject:
    check_tenant_id(tenant_id)
    check_name(bucket)
    check_key(key)
    settings = get_settings()
    if len(data) > settings.keep_max_object_bytes:
        raise KeepTooLarge("object exceeds maximum size")

    await tenant_lock(db, tenant_id)
    stmt = select(KeepObject).where(
        KeepObject.tenant_id == tenant_id,
        KeepObject.bucket == bucket,
        KeepObject.key == key,
    )
    existing = (await db.execute(stmt)).scalar_one_or_none()
    await check_quota(
        db, tenant_id, adding=len(data), freeing=existing.size_bytes if existing else 0
    )

    backend = backend or get_backend()
    path = storage_path(tenant_id, bucket, key)
    old_path = existing.storage_path if existing else None
    await backend.put(path, data)
    if existing is None:
        existing = KeepObject(
            tenant_id=tenant_id,
            bucket=bucket,
            key=key,
            created_by=user_id,
        )
        db.add(existing)
    existing.size_bytes = len(data)
    existing.content_type = content_type or "application/octet-stream"
    existing.sha256 = hashlib.sha256(data).hexdigest()
    existing.storage_path = path
    try:
        await db.commit()
    except BaseException:
        try:
            await backend.delete(path)
        except Exception:
            logger.warning("keep: could not remove unsaved file %s", path, exc_info=True)
        raise
    if old_path and old_path != path:
        await backend.delete(old_path)
    return existing


async def get_object(db, *, tenant_id, bucket, key, backend=None) -> tuple[KeepObject, bytes]:
    check_tenant_id(tenant_id)
    check_name(bucket)
    check_key(key)
    row = (
        await db.execute(
            select(KeepObject).where(
                KeepObject.tenant_id == tenant_id,
                KeepObject.bucket == bucket,
                KeepObject.key == key,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise KeepNotFound("object not found")
    backend = backend or get_backend()
    data = await backend.get(row.storage_path)
    if data is None:
        # A save may have replaced the file between our read and the fetch: read once more.
        await db.refresh(row)
        data = await backend.get(row.storage_path)
    if data is None:
        raise KeepNotFound("object not found")
    return row, data


async def delete_object(db, *, tenant_id, bucket, key, backend=None) -> None:
    check_tenant_id(tenant_id)
    check_name(bucket)
    check_key(key)
    row = (
        await db.execute(
            select(KeepObject).where(
                KeepObject.tenant_id == tenant_id,
                KeepObject.bucket == bucket,
                KeepObject.key == key,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise KeepNotFound("object not found")
    # The row goes first: a failed commit then leaves the file in place, never a row
    # without its file. A missing file does not stop the delete.
    path = row.storage_path
    await db.delete(row)
    await db.commit()
    await (backend or get_backend()).delete(path)


async def list_objects(
    db, *, tenant_id, bucket, prefix="", limit=100, cursor=None
) -> tuple[list[KeepObject], str | None]:
    check_tenant_id(tenant_id)
    check_name(bucket)
    query = select(KeepObject).where(
        KeepObject.tenant_id == tenant_id,
        KeepObject.bucket == bucket,
        KeepObject.key.startswith(prefix, autoescape=True),
    )
    if cursor is not None:
        query = query.where(KeepObject.key > cursor)
    query = query.order_by(KeepObject.key).limit(limit)
    rows = list((await db.execute(query)).scalars().all())
    return rows, rows[-1].key if len(rows) == limit else None


async def tenant_usage(db, *, tenant_id) -> dict:
    check_tenant_id(tenant_id)
    rows = (
        await db.execute(
            select(
                KeepObject.bucket,
                func.count(KeepObject.id),
                func.coalesce(func.sum(KeepObject.size_bytes), 0),
            )
            .where(KeepObject.tenant_id == tenant_id)
            .group_by(KeepObject.bucket)
            .order_by(KeepObject.bucket)
        )
    ).all()
    buckets = [
        {"bucket": bucket, "objects": int(objects), "bytes": int(size)}
        for bucket, objects, size in rows
    ]
    kinds = await tenant_bytes(db, tenant_id)
    return {
        "buckets": buckets,
        "object_bytes": kinds["objects"],
        "sync_bytes": kinds["sync"],
        "search_bytes": kinds["search"],
        "used_bytes": sum(kinds.values()),
        "quota_bytes": get_settings().keep_storage_quota_bytes,
    }
