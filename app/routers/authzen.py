"""OpenID AuthZEN Authorization API 1.0 adapter (merge plan W13), at /api/access/v1.

POST /evaluation        one decision                       {"decision": bool}
POST /evaluations       up to 100, with shared defaults and evaluations_semantic
POST /search/subject    subjects of a type allowed an action on a resource (admin)
POST /search/resource   resources of a type a subject is allowed an action on
POST /search/action     actions a subject is allowed on a resource

The PDP is the same engine and access rule as /authz/v1: a caller may ask about
their own subject (``user:<their id>``); anyone else needs a global sys.admin
grant or superadmin. An entity ``{"type": t, "id": i}`` is the reference
``t:i``; an action name is a relation or policy action. ``subject.properties``
and ``resource.properties`` feed ABAC policies as attributes. The namespace is
the ``namespace`` query parameter (default ``default``). Answers are plain
AuthZEN JSON; ``X-Request-ID`` is echoed. Metadata is served at
``/.well-known/authzen-configuration`` (routers/well_known.py).
"""
import re
from typing import Any, Literal

import services.fga_service as fga_svc
from database import get_db
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from middleware.auth import require_user
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from routers.authz_v1 import (
    MAX_BATCH,
    MAX_LIST,
    CheckRequest,
    _decide,
    _decide_logged,
    _require_admin,
    _require_subject,
)

router = APIRouter(prefix="/access/v1", tags=["authzen"])

PATHS = ("evaluation", "evaluations", "search/subject", "search/resource", "search/action")
MAX_ACTIONS = 100
_NS = Query("default", max_length=128)


class Entity(BaseModel):
    type: str = Field(..., min_length=1, max_length=128)
    id: str = Field(..., min_length=1, max_length=383)
    properties: dict[str, Any] | None = None

    @field_validator("type")
    @classmethod
    def _plain_type(cls, v: str) -> str:
        if ":" in v or "#" in v:
            raise ValueError("type must not contain ':' or '#'")
        return v

    @property
    def ref(self) -> str:
        return f"{self.type}:{self.id}"


class TypedEntity(Entity):
    id: str | None = Field(None, max_length=383)  # search requests name only the type


class Action(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    properties: dict[str, Any] | None = None


class EvaluationRequest(BaseModel):
    subject: Entity
    action: Action
    resource: Entity
    context: dict[str, Any] | None = None


class EvaluationItem(BaseModel):
    subject: Entity | None = None
    action: Action | None = None
    resource: Entity | None = None
    context: dict[str, Any] | None = None


class EvaluationOptions(BaseModel):
    evaluations_semantic: Literal["execute_all", "deny_on_first_deny",
                                  "permit_on_first_permit"] = "execute_all"


class EvaluationsRequest(EvaluationItem):
    evaluations: list[EvaluationItem] = Field(..., min_length=1, max_length=MAX_BATCH)
    options: EvaluationOptions | None = None


class SubjectSearchRequest(BaseModel):
    subject: TypedEntity
    action: Action
    resource: Entity
    context: dict[str, Any] | None = None


class ResourceSearchRequest(BaseModel):
    subject: Entity
    action: Action
    resource: TypedEntity
    context: dict[str, Any] | None = None


class ActionSearchRequest(BaseModel):
    subject: Entity
    resource: Entity
    context: dict[str, Any] | None = None


def _check(subject: Entity, action: Action, resource: Entity, context, namespace: str) -> CheckRequest:
    return CheckRequest(subject=subject.ref, action=action.name, resource=resource.ref,
                        namespace=namespace, context=context,
                        subject_attributes=subject.properties,
                        resource_attributes=resource.properties)


_RID_OK = re.compile(r"[A-Za-z0-9._:/=+-]+")


def _echo(request: Request, response: Response) -> None:
    rid = request.headers.get("x-request-id", "")[:128]
    if rid and _RID_OK.fullmatch(rid):
        response.headers["X-Request-ID"] = rid


def _split(ref: str) -> dict:
    t, _, i = ref.partition(":")
    return {"type": t, "id": i}


@router.post("/evaluation")
async def evaluation(body: EvaluationRequest, request: Request, response: Response,
                     namespace: str = _NS, db: AsyncSession = Depends(get_db),
                     user=Depends(require_user)):
    _echo(request, response)
    check = _check(body.subject, body.action, body.resource, body.context, namespace)
    await _require_subject(db, user, check.subject, None)
    return {"decision": (await _decide_logged(db, check, request, user)).allowed}


@router.post("/evaluations")
async def evaluations(body: EvaluationsRequest, request: Request, response: Response,
                      namespace: str = _NS, db: AsyncSession = Depends(get_db),
                      user=Depends(require_user)):
    _echo(request, response)
    checks = []
    for item in body.evaluations:
        subject, action, resource = (item.subject or body.subject, item.action or body.action,
                                     item.resource or body.resource)
        if subject is None or action is None or resource is None:
            raise HTTPException(422, "each evaluation needs a subject, action and resource")
        context = item.context if item.context is not None else body.context
        checks.append(_check(subject, action, resource, context, namespace))
    for check in checks:  # authorise every item before answering any
        await _require_subject(db, user, check.subject, None)
    semantic = (body.options or EvaluationOptions()).evaluations_semantic
    results = []
    for check in checks:
        allowed = (await _decide_logged(db, check, request, user)).allowed
        results.append({"decision": allowed})
        if (semantic == "deny_on_first_deny" and not allowed) or \
           (semantic == "permit_on_first_permit" and allowed):
            break
    return {"evaluations": results}


@router.post("/search/subject")
async def search_subject(body: SubjectSearchRequest, request: Request, response: Response,
                         namespace: str = _NS, db: AsyncSession = Depends(get_db),
                         user=Depends(require_user)):
    _echo(request, response)
    await _require_admin(db, user)
    try:
        refs = await fga_svc.engine_for(db).list_subjects(
            object=body.resource.ref, relation=body.action.name, namespace=namespace,
            subject_type=body.subject.type)
    except ValueError:
        raise HTTPException(422, "invalid resource reference")
    results = [_split(r) for r in refs if "#" not in r][:MAX_LIST]
    return {"results": results, "page": {"next_token": ""}}


@router.post("/search/resource")
async def search_resource(body: ResourceSearchRequest, request: Request, response: Response,
                          namespace: str = _NS, db: AsyncSession = Depends(get_db),
                          user=Depends(require_user)):
    _echo(request, response)
    await _require_subject(db, user, body.subject.ref, None)
    try:
        refs = await fga_svc.engine_for(db).list_objects(
            subject=body.subject.ref, relation=body.action.name,
            object_type=body.resource.type, namespace=namespace, limit=MAX_LIST)
    except ValueError:
        raise HTTPException(422, "invalid subject reference")
    return {"results": [_split(r) for r in refs[:MAX_LIST]], "page": {"next_token": ""}}


@router.post("/search/action")
async def search_action(body: ActionSearchRequest, request: Request, response: Response,
                        namespace: str = _NS, db: AsyncSession = Depends(get_db),
                        user=Depends(require_user)):
    _echo(request, response)
    await _require_subject(db, user, body.subject.ref, None)
    model = await fga_svc.engine_for(db).get_model(namespace=namespace)
    type_def = model.types.get(body.resource.type) if model else None
    names = sorted(type_def.relations)[:MAX_ACTIONS] if type_def else []
    results = []
    for name in names:
        check = _check(body.subject, Action(name=name), body.resource, body.context, namespace)
        if (await _decide(db, check)).allowed:
            results.append({"name": name})
    return {"results": results}
