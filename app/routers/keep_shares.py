from database import get_db
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from middleware.auth import require_user
from models.user import User
from services import fga_service
from services.keep_names import KeepNameError, check_name, check_tenant_id
from sqlalchemy import func, select
from utils.errors import public_message

from routers.keep_common import audit

router = APIRouter(prefix="/shares", tags=["keep"])
KINDS = {"bucket", "app", "channel", "all"}
RELATIONS = {"read", "write", "admin"}
MAX_SHARES = 1000  # share tuples one owner may hold


class _ShareError(ValueError):
    def __init__(self, message, field):
        self.message = message
        self.field = field


def _bad(exc):
    if isinstance(exc, KeepNameError):
        return JSONResponse(status_code=400, content={"error": "BAD_NAME", "message": public_message(exc, "Invalid name"), "field": exc.field})
    return JSONResponse(status_code=400, content={"error": "BAD_REQUEST", "message": exc.message, "field": exc.field})


def _validate(values, *, relation_required=True):
    kind = values.get("kind")
    if kind not in KINDS:
        raise _ShareError("kind must be bucket, app, channel or all", "kind")
    name = values.get("name")
    if kind == "all":
        if name is not None:
            raise _ShareError("name must be absent for kind all", "name")
        object_id = "*"
    else:
        if name is None:
            raise _ShareError("name is required", "name")
        name = check_name(name, field="name")
        object_id = name if kind == "bucket" else f"{kind}:{name}"
    relation = values.get("relation")
    if relation not in RELATIONS and (relation is not None or relation_required):
        raise _ShareError("relation must be read, write or admin", "relation")
    user_id = values.get("user_id")
    if not isinstance(user_id, str):
        raise _ShareError("user_id is required", "user_id")
    try:
        check_tenant_id(user_id)
    except KeepNameError as exc:
        raise KeepNameError("user_id", str(exc)) from exc
    return kind, name, object_id, user_id, relation


async def _payload(request):
    try:
        values = await request.json()
    except Exception as exc:
        raise _ShareError("request body must be a JSON object", "body") from exc
    if not isinstance(values, dict):
        raise _ShareError("request body must be a JSON object", "body")
    return values


async def _query(request):
    values = dict(request.query_params)
    if "name" not in values:
        values["name"] = None
    return values


@router.post("")
async def share(request: Request, db=Depends(get_db), user=Depends(require_user)):
    try:
        kind, name, object_id, user_id, relation = _validate(await _payload(request))
        if user_id == str(user.id):
            raise _ShareError("cannot share with yourself", "user_id")
        if (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none() is None:
            return JSONResponse(status_code=404, content={"error": "NOT_FOUND", "message": "user not found"})
        held = await db.scalar(
            select(func.count()).select_from(fga_service.FGATuple).where(
                fga_service.FGATuple.namespace == f"keep:{user.id}",
                ~((fga_service.FGATuple.object_id == object_id)
                  & (fga_service.FGATuple.subject_id == user_id)),
            )
        )
        if (held or 0) >= MAX_SHARES:
            raise _ShareError(f"at most {MAX_SHARES} shares per owner", "user_id")
        # A share is one level: lowering write to read must not leave write behind.
        for other in sorted(RELATIONS - {relation}):
            await fga_service.delete_tuple(
                db, namespace=f"keep:{user.id}", object_type="keep_bucket", object_id=object_id,
                relation=other, subject_type="user", subject_id=user_id, actor=str(user.id),
            )
        await fga_service.write_tuple(
            db, namespace=f"keep:{user.id}", object_type="keep_bucket", object_id=object_id,
            relation=relation, subject_type="user", subject_id=user_id, created_by=str(user.id),
        )
        result = {"kind": kind, "name": name, "user_id": user_id, "relation": relation}
        await audit(db, request, "SHARE", user=user, result="success", params=result)
        return result
    except (KeepNameError, _ShareError) as exc:
        return _bad(exc)


@router.delete("")
async def unshare(request: Request, db=Depends(get_db), user=Depends(require_user)):
    try:
        kind, name, object_id, user_id, relation = _validate(
            await _query(request), relation_required=False
        )
        # With no relation given, every level goes, so no access is left behind.
        result = False
        for level in sorted({relation} if relation else RELATIONS):
            result = await fga_service.delete_tuple(
                db, namespace=f"keep:{user.id}", object_type="keep_bucket", object_id=object_id,
                relation=level, subject_type="user", subject_id=user_id, actor=str(user.id),
            ) or result
        await audit(
            db, request, "UNSHARE", user=user, result="success",
            params={"kind": kind, "name": name, "user_id": user_id, "relation": relation},
        )
        return {"deleted": result}
    except (KeepNameError, _ShareError) as exc:
        return _bad(exc)


@router.get("")
async def list_shares(request: Request, db=Depends(get_db), user=Depends(require_user)):
    cursor = request.query_params.get("cursor") or None
    raw_limit = request.query_params.get("limit", "100")
    try:
        limit = int(raw_limit)
    except ValueError:
        return _bad(_ShareError("limit must be an integer from 1 to 500", "limit"))
    if not 1 <= limit <= 500:
        return _bad(_ShareError("limit must be an integer from 1 to 500", "limit"))
    try:
        rows, next_cursor = await fga_service.read_tuples(
            db, namespace=f"keep:{user.id}", object_type="keep_bucket", subject_type="user",
            limit=limit, cursor=cursor,
        )
    except ValueError as exc:
        return _bad(_ShareError(str(exc), "cursor"))
    items = []
    for row in rows:
        object_id = row["object"].split(":", 1)[1]
        if object_id == "*":
            kind, name = "all", None
        elif object_id.startswith("app:"):
            kind, name = "app", object_id[4:]
        elif object_id.startswith("channel:"):
            kind, name = "channel", object_id[8:]
        else:
            kind, name = "bucket", object_id
        items.append({
            "kind": kind, "name": name,
            "user_id": row["subject"].split(":", 1)[1], "relation": row["relation"],
        })
    return {"items": items, "next_cursor": next_cursor}
