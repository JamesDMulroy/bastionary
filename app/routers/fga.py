"""Fine-Grained Authorization (FGA) router.

POST /fga/check          may the subject hold the relation? (self, or admin)
POST /fga/write          add a tuple, optionally time-bounded      (admin)
POST /fga/delete         remove a tuple                            (admin)
POST /fga/read           one page of tuples, with a cursor         (admin)
GET  /fga/expand         direct subjects of object#relation        (admin)
POST /fga/sweep-expired  delete tuples whose expiry has passed     (admin)
GET  /fga/changes        the change feed after a consistency token (admin)

Changes return a consistency_token for the state they produced.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_permission, require_user
from schemas.fga import ChangesQuery, TupleCheck, TupleDelete, TupleRead, TupleWrite
from utils.errors import success_response
import services.fga_changes as fga_changes
import services.fga_service as fga_svc

router = APIRouter(prefix="/fga", tags=["fga"])

# Same rule as the FGA.* commands: any signed-in user may check their own
# access; only an admin may check others, change the graph or read it whole.
require_fga_admin = require_permission("sys.admin")


@router.post("/check")
async def fga_check(
    body: TupleCheck,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_user),
):
    if not await fga_svc.may_check_subject(db, user, body.subject_type, body.subject_id):
        raise HTTPException(403, "Permission required: sys.admin")
    allowed = await fga_svc.check(db, **body.model_dump())
    return success_response("FGA.CHECK", {
        "allowed": allowed,
        "object": f"{body.object_type}:{body.object_id}",
        "relation": body.relation,
        "subject": f"{body.subject_type}:{body.subject_id}",
    })


@router.post("/write")
async def fga_write(
    body: TupleWrite,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    try:
        result = await fga_svc.write_tuple(db, created_by=str(user.id), **body.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    token = await fga_changes.current_token(db)
    await db.commit()
    return success_response("FGA.WRITE", {**result, "consistency_token": token})


@router.post("/delete")
async def fga_delete(
    body: TupleDelete,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    deleted = await fga_svc.delete_tuple(db, actor=str(user.id), **body.model_dump())
    token = await fga_changes.current_token(db)
    await db.commit()
    return success_response("FGA.DELETE", {"deleted": deleted, "consistency_token": token})


@router.post("/read")
async def fga_read(
    body: TupleRead,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    try:
        tuples, next_cursor = await fga_svc.read_tuples(db, **body.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    return success_response("FGA.READ", {"tuples": tuples, "total": len(tuples),
                                         "next_cursor": next_cursor})


@router.get("/expand")
async def fga_expand(
    object_type: str = Query(..., min_length=1, max_length=128),
    object_id: str = Query(..., min_length=1, max_length=256),
    relation: str = Query(..., min_length=1, max_length=128),
    namespace: str = Query("default", min_length=1, max_length=128),
    limit: int = Query(1000, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    tuples = await fga_svc.expand(db, object_type=object_type, object_id=object_id,
                                  relation=relation, namespace=namespace, limit=limit)
    return success_response("FGA.EXPAND", {"subjects": tuples, "total": len(tuples)})


@router.post("/sweep-expired")
async def fga_sweep_expired(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    removed = await fga_svc.sweep_expired(db, actor=str(user.id))
    pruned = await fga_changes.prune(db)
    token = await fga_changes.current_token(db)
    await db.commit()
    return success_response("FGA.SWEEP_EXPIRED", {"removed": removed, "changes_pruned": pruned,
                                                  "consistency_token": token})


@router.get("/changes")
async def fga_changes_feed(
    since: str | None = Query(None, max_length=128),
    namespace: str | None = Query(None, min_length=1, max_length=128),
    entity: str | None = Query(None, pattern="^(tuple|model)$"),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    try:
        data = await fga_changes.page(db, **ChangesQuery(
            since=since, namespace=namespace, entity=entity, limit=limit).model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    return success_response("FGA.CHANGES", data)

