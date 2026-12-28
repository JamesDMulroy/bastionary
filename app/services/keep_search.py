"""Keep document indexing and simple database-backed search."""

import json
import re
from datetime import UTC, datetime

from models.keep import KeepSearchDoc
from sqlalchemy import select

from services.keep_names import check_entity_id, check_name, check_tenant_id
from services.keep_storage import KeepNotFound, check_quota, tenant_lock
from services.keep_sync import KeepBadRequest

MAX_DOC_BYTES = 64 * 1024
MAX_WORDS = 10
CANDIDATES = 500


def doc_text(doc) -> str:
    """Flatten searchable scalar values, excluding dictionary keys and booleans."""
    values = []

    def walk(value):
        if isinstance(value, dict):
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
        elif isinstance(value, str) or (
            isinstance(value, (int, float)) and not isinstance(value, bool)
        ):
            values.append(str(value))

    walk(doc)
    return " ".join(values).casefold()


def _has_nul(value) -> bool:
    if isinstance(value, str):
        return "\x00" in value
    if isinstance(value, dict):
        return any(_has_nul(k) or _has_nul(v) for k, v in value.items())
    if isinstance(value, list):
        return any(_has_nul(v) for v in value)
    return False


async def index_doc(db, *, tenant_id, app_name, doc_id, doc: dict) -> None:
    check_tenant_id(tenant_id)
    check_name(app_name, field="app")
    check_entity_id(doc_id, field="doc_id")
    if not isinstance(doc, dict):
        raise KeepBadRequest("doc must be an object")
    try:
        # ensure_ascii=False so a lone surrogate fails here, not in the database.
        raw = json.dumps(doc, ensure_ascii=False)
        encoded = raw.encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise KeepBadRequest("doc must be JSON serializable") from exc
    if _has_nul(doc):
        # PostgreSQL text and JSON columns cannot hold a NUL character.
        raise KeepBadRequest("doc must not contain NUL characters")
    if len(encoded) > MAX_DOC_BYTES:
        raise KeepBadRequest("doc is too large")

    text = doc_text(doc)
    size = len(encoded) + len(text.encode("utf-8"))
    # Lock first, so the old size read below cannot go stale.
    await tenant_lock(db, tenant_id)
    row = await db.get(KeepSearchDoc, (tenant_id, app_name, doc_id))
    await check_quota(db, tenant_id, adding=size, freeing=row.size_bytes if row else 0)
    if row is None:
        row = KeepSearchDoc(
            tenant_id=tenant_id,
            app_name=app_name,
            doc_id=doc_id,
            body=doc,
            text=text,
            size_bytes=size,
        )
        db.add(row)
    else:
        row.body = doc
        row.text = text
        row.size_bytes = size
        row.updated_at = datetime.now(UTC).replace(tzinfo=None)
    await db.commit()


async def delete_doc(db, *, tenant_id, app_name, doc_id) -> None:
    check_tenant_id(tenant_id)
    check_name(app_name, field="app")
    check_entity_id(doc_id, field="doc_id")
    row = await db.get(KeepSearchDoc, (tenant_id, app_name, doc_id))
    if row is None:
        raise KeepNotFound("search document not found")
    await db.delete(row)
    await db.commit()


async def search(db, *, tenant_id, app_name, q: str, limit: int = 20) -> dict:
    check_tenant_id(tenant_id)
    check_name(app_name, field="app")
    words = []
    for word in re.findall(r"\w+", q.casefold()):
        if word not in words:
            words.append(word)
        if len(words) == MAX_WORDS:
            break
    if not words:
        raise KeepBadRequest("q needs a word")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise KeepBadRequest("limit must be 1-100")

    # Rank on doc_id and text only; load bodies just for the hits returned.
    statement = select(KeepSearchDoc.doc_id, KeepSearchDoc.text).where(
        KeepSearchDoc.tenant_id == tenant_id,
        KeepSearchDoc.app_name == app_name,
    )
    for word in words:
        statement = statement.where(KeepSearchDoc.text.contains(word, autoescape=True))
    # Past CANDIDATES matches, rank only the newest ones.
    statement = statement.order_by(KeepSearchDoc.updated_at.desc(), KeepSearchDoc.doc_id).limit(CANDIDATES)
    rows = (await db.execute(statement)).all()
    ranked = sorted(
        ((sum(text.count(word) for word in words), doc_id) for doc_id, text in rows),
        key=lambda item: (-item[0], item[1]),
    )[:limit]
    bodies = dict((await db.execute(
        select(KeepSearchDoc.doc_id, KeepSearchDoc.body).where(
            KeepSearchDoc.tenant_id == tenant_id,
            KeepSearchDoc.app_name == app_name,
            KeepSearchDoc.doc_id.in_([doc_id for _, doc_id in ranked]),
        )
    )).all()) if ranked else {}
    return {
        "hits": [
            {"doc_id": doc_id, "score": score, "doc": bodies.get(doc_id)}
            for score, doc_id in ranked
        ],
        "count": len(ranked),
    }
