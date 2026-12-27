"""Authorization decision API (merge plan W6), mounted at /api/authz/v1.

POST /check          one decision
POST /batch-check    up to 100 decisions
POST /explain        a decision with its evaluation trace        (admin)
POST /expand         direct subjects of object#relation           (admin)
POST /list-objects   objects a subject reaches through a relation
POST /list-subjects  subjects holding a relation on an object     (admin)

Access rule, the same as /fga: any signed-in user may ask about their own
subject (``user:<their id>``); asking about anyone else, reading the graph, or
sending context tuples (ephemeral grants that could forge an "allowed") needs a
global sys.admin grant or superadmin.
"""

import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user
from utils.errors import success_response
import services.fga_service as fga_svc
import services.fga_changes as fga_changes
import services.fga_decisions as fga_decisions
from authz_engine.engine import AuthorizationEngine

router = APIRouter(prefix="/authz/v1", tags=["authz"])

MAX_BATCH = 100
MAX_CONTEXT_TUPLES = 100
MAX_LIST = 1000


class ContextTuple(BaseModel):
    object: str = Field(..., max_length=512)
    relation: str = Field(..., max_length=128)
    subject: str = Field(..., max_length=512)


class CheckRequest(BaseModel):
    subject: str = Field(..., max_length=512)
    action: str = Field(..., max_length=128)
    resource: str = Field(..., max_length=512)
    namespace: str = Field("default", max_length=128)
    context: dict[str, Any] | None = None
    subject_attributes: dict[str, Any] | None = None
    resource_attributes: dict[str, Any] | None = None
    context_tuples: list[ContextTuple] | None = Field(None, max_length=MAX_CONTEXT_TUPLES)
    # Accepted for client compatibility: checks always read the database, so
    # every token from a committed write is already satisfied.
    consistency_token: str | None = Field(None, max_length=128)


class BatchCheckRequest(BaseModel):
    checks: list[CheckRequest] = Field(..., min_length=1, max_length=MAX_BATCH)


class ExpandRequest(BaseModel):
    object: str = Field(..., max_length=512)
    relation: str = Field(..., max_length=128)
    namespace: str = Field("default", max_length=128)
    limit: int = Field(MAX_LIST, ge=1, le=MAX_LIST)


class ListObjectsRequest(BaseModel):
    subject: str = Field(..., max_length=512)
    relation: str = Field(..., max_length=128)
    object_type: str = Field(..., max_length=128)
    namespace: str = Field("default", max_length=128)
    limit: int = Field(100, ge=1, le=MAX_LIST)
    context_tuples: list[ContextTuple] | None = Field(None, max_length=MAX_CONTEXT_TUPLES)


class ListSubjectsRequest(BaseModel):
    object: str = Field(..., max_length=512)
    relation: str = Field(..., max_length=128)
    namespace: str = Field("default", max_length=128)
    subject_type: str | None = Field(None, max_length=128)
    context_tuples: list[ContextTuple] | None = Field(None, max_length=MAX_CONTEXT_TUPLES)


def _forbidden() -> HTTPException:
    return HTTPException(403, "Permission required: sys.admin")


async def _is_admin(db: AsyncSession, user) -> bool:
    # may_check_subject with a subject that can never be the caller's own.
    return await fga_svc.may_check_subject(db, user, "", "")


async def _require_admin(db: AsyncSession, user) -> None:
    if not await _is_admin(db, user):
        raise _forbidden()


async def _require_subject(db: AsyncSession, user, subject: str, context_tuples) -> None:
    """The caller may ask about ``subject``, and send context tuples only as admin."""
    s_type, _, s_id = subject.partition(":")
    if "#" in s_id:  # a subject set (group#member) is never the caller themselves
        s_type, s_id = "", ""
    if not await fga_svc.may_check_subject(db, user, s_type, s_id):
        raise _forbidden()
    if context_tuples and not await _is_admin(db, user):
        raise _forbidden()


def _context(items, namespace: str):
    if not items:
        return None
    try:
        return AuthorizationEngine.parse_context_tuples(
            [it.model_dump() for it in items], namespace)
    except (ValueError, KeyError):
        raise HTTPException(422, "invalid context tuple")


def _decision_dict(d, *, trace: bool = False) -> dict:
    out = {"allowed": d.allowed, "matched_by": d.matched_by, "reason": d.reason,
           "namespace": d.namespace}
    if trace:
        out["trace"] = [{"depth": s.depth, "step": s.step, "kind": s.kind, "matched": s.matched}
                        for s in d.trace]
    return out


async def _decide(db: AsyncSession, body: CheckRequest, *, trace: bool = False):
    engine = fga_svc.engine_for(db)
    fn = engine.explain if trace else engine.check
    try:
        return await fn(
            subject=body.subject, action=body.action, resource=body.resource,
            context=body.context, subject_attributes=body.subject_attributes,
            resource_attributes=body.resource_attributes, namespace=body.namespace,
            context_tuples=_context(body.context_tuples, body.namespace),
        )
    except ValueError:
        raise HTTPException(422, "invalid subject or resource reference")


async def _decide_logged(db: AsyncSession, body: CheckRequest, request: Request, user):
    started = time.perf_counter()
    d = await _decide(db, body)
    await fga_decisions.record(
        db, namespace=d.namespace or body.namespace, subject=body.subject,
        action=body.action, resource=body.resource, allowed=d.allowed,
        matched_by=d.matched_by, reason=d.reason, actor=str(user.id),
        api_key_id=getattr(request.state, "api_key_id", None),
        latency_ms=(time.perf_counter() - started) * 1000)
    return d


@router.post("/check")
async def authz_check(body: CheckRequest, request: Request, db: AsyncSession = Depends(get_db),
                      user=Depends(require_user)):
    await _require_subject(db, user, body.subject, body.context_tuples)
    data = _decision_dict(await _decide_logged(db, body, request, user))
    data["consistency_token"] = await fga_changes.current_token(db)
    return success_response("AUTHZ.CHECK", data)


@router.post("/batch-check")
async def authz_batch_check(body: BatchCheckRequest, request: Request,
                            db: AsyncSession = Depends(get_db), user=Depends(require_user)):
    for c in body.checks:  # authorise every item before answering any
        await _require_subject(db, user, c.subject, c.context_tuples)
    results = [_decision_dict(await _decide_logged(db, c, request, user)) for c in body.checks]
    return success_response("AUTHZ.BATCH_CHECK", {
        "results": results, "consistency_token": await fga_changes.current_token(db)})


@router.post("/explain")
async def authz_explain(body: CheckRequest, db: AsyncSession = Depends(get_db),
                        user=Depends(require_user)):
    await _require_admin(db, user)
    return success_response("AUTHZ.EXPLAIN", _decision_dict(await _decide(db, body, trace=True), trace=True))


@router.post("/expand")
async def authz_expand(body: ExpandRequest, db: AsyncSession = Depends(get_db),
                       user=Depends(require_user)):
    await _require_admin(db, user)
    o_type, sep, o_id = body.object.partition(":")
    if not sep or not o_type or not o_id:
        raise HTTPException(422, "invalid object reference")
    tuples = await fga_svc.expand(db, object_type=o_type, object_id=o_id,
                                  relation=body.relation, namespace=body.namespace,
                                  limit=body.limit)
    subjects = [t["subject"] for t in tuples]
    return success_response("AUTHZ.EXPAND", {"object": body.object, "relation": body.relation,
                                             "namespace": body.namespace, "subjects": subjects})


@router.post("/list-objects")
async def authz_list_objects(body: ListObjectsRequest, db: AsyncSession = Depends(get_db),
                             user=Depends(require_user)):
    await _require_subject(db, user, body.subject, body.context_tuples)
    try:
        objects = await fga_svc.engine_for(db).list_objects(
            subject=body.subject, relation=body.relation, object_type=body.object_type,
            namespace=body.namespace, limit=body.limit,
            context_tuples=_context(body.context_tuples, body.namespace))
    except ValueError:
        raise HTTPException(422, "invalid subject reference")
    return success_response("AUTHZ.LIST_OBJECTS", {"objects": objects[:body.limit]})


@router.post("/list-subjects")
async def authz_list_subjects(body: ListSubjectsRequest, db: AsyncSession = Depends(get_db),
                              user=Depends(require_user)):
    await _require_admin(db, user)
    try:
        subjects = await fga_svc.engine_for(db).list_subjects(
            object=body.object, relation=body.relation, namespace=body.namespace,
            subject_type=body.subject_type,
            context_tuples=_context(body.context_tuples, body.namespace))
    except ValueError:
        raise HTTPException(422, "invalid object reference")
    return success_response("AUTHZ.LIST_SUBJECTS", {"subjects": subjects[:MAX_LIST]})
