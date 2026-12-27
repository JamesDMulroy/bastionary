"""Fine-Grained Authorization (FGA) router.

GET/POST /fga/check
POST     /fga/write
DELETE   /fga/delete
GET      /fga/read
GET      /fga/expand
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_permission, require_user
from utils.errors import success_response
import services.fga_service as fga_svc

router = APIRouter(prefix="/fga", tags=["fga"])

# Same rule as the FGA.* commands: any signed-in user may check their own
# access; only an admin may check others, change the graph or read it whole.
require_fga_admin = require_permission("sys.admin")


class CheckRequest(BaseModel):
    object_type: str
    object_id: str
    relation: str
    subject_type: str
    subject_id: str
    namespace: str = "default"


class WriteRequest(BaseModel):
    object_type: str
    object_id: str
    relation: str
    subject_type: str
    subject_id: str
    subject_relation: str | None = None
    namespace: str = "default"


class DeleteRequest(BaseModel):
    object_type: str
    object_id: str
    relation: str
    subject_type: str
    subject_id: str
    subject_relation: str | None = None
    namespace: str = "default"


class ReadRequest(BaseModel):
    object_type: str | None = None
    object_id: str | None = None
    relation: str | None = None
    subject_type: str | None = None
    subject_id: str | None = None
    namespace: str = "default"
    limit: int = Field(100, ge=1, le=1000)
    offset: int = Field(0, ge=0)


@router.post("/check")
async def fga_check(
    body: CheckRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_user),
):
    if not await fga_svc.may_check_subject(db, user, body.subject_type, body.subject_id):
        raise HTTPException(403, "Permission required: sys.admin")
    allowed = await fga_svc.check(
        db,
        object_type=body.object_type,
        object_id=body.object_id,
        relation=body.relation,
        subject_type=body.subject_type,
        subject_id=body.subject_id,
        namespace=body.namespace,
    )
    return success_response("FGA.CHECK", {
        "allowed": allowed,
        "object": f"{body.object_type}:{body.object_id}",
        "relation": body.relation,
        "subject": f"{body.subject_type}:{body.subject_id}",
    })


@router.post("/write")
async def fga_write(
    body: WriteRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    result = await fga_svc.write_tuple(
        db,
        object_type=body.object_type,
        object_id=body.object_id,
        relation=body.relation,
        subject_type=body.subject_type,
        subject_id=body.subject_id,
        subject_relation=body.subject_relation,
        namespace=body.namespace,
        created_by=str(user.id),
    )
    await db.commit()
    return success_response("FGA.WRITE", result)


@router.post("/delete")
async def fga_delete(
    body: DeleteRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    deleted = await fga_svc.delete_tuple(
        db,
        object_type=body.object_type,
        object_id=body.object_id,
        relation=body.relation,
        subject_type=body.subject_type,
        subject_id=body.subject_id,
        subject_relation=body.subject_relation,
        namespace=body.namespace,
    )
    await db.commit()
    return success_response("FGA.DELETE", {"deleted": deleted})


@router.post("/read")
async def fga_read(
    body: ReadRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    tuples = await fga_svc.read_tuples(
        db,
        object_type=body.object_type,
        object_id=body.object_id,
        relation=body.relation,
        subject_type=body.subject_type,
        subject_id=body.subject_id,
        namespace=body.namespace,
        limit=body.limit,
        offset=body.offset,
    )
    return success_response("FGA.READ", {"tuples": tuples, "total": len(tuples)})


@router.get("/expand")
async def fga_expand(
    object_type: str,
    object_id: str,
    relation: str,
    namespace: str = "default",
    limit: int = Query(1000, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_fga_admin),
):
    tuples = await fga_svc.expand(
        db,
        object_type=object_type,
        object_id=object_id,
        relation=relation,
        namespace=namespace,
        limit=limit,
    )
    return success_response("FGA.EXPAND", {"subjects": tuples, "total": len(tuples)})
