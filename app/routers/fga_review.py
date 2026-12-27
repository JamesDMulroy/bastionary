"""FGA model review: find mistakes and see what a change would do, before publishing.

POST /fga/model/analyze   lint a model: dangling references, computed cycles,
                          unused relations, shadowed or catch-all policies
POST /fga/model/diff      relation-level diff, each change labelled
                          widened / narrowed / changed
POST /fga/model/impact    replay the live tuples against both models and list
                          the decisions that flip (gained first)

The model under review ("to") is a stored version (``to_version``) or a
candidate DSL (``dsl``). The model it is compared with ("from") is a stored
version (``from_version``) or, by default, the namespace's current model.
Nothing is stored. Admin-only, like the other model routes.
"""

import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from authz_engine.analyze import analyze_model
from authz_engine.dsl import DSLParseError, parse_model
from authz_engine.model import AuthorizationModel, validate_references
from database import get_db
from routers.fga_model import _version, require_fga_admin
import services.fga_impact as fga_impact
from services.fga_service import store_for
from utils.errors import success_response

router = APIRouter(prefix="/fga/model", tags=["fga"])

_BAD = (KeyError, ValueError, TypeError, AttributeError, RecursionError)


class ModelReviewRequest(BaseModel):
    namespace: str = Field(default="default", min_length=1, max_length=128)
    dsl: str | None = Field(default=None, max_length=200_000)
    from_version: int | None = Field(default=None, ge=1)
    to_version: int | None = Field(default=None, ge=1)


def _parse_dsl(dsl: str, *, strict: bool) -> AuthorizationModel:
    """Parse a candidate. Strict (diff, impact) also refuses what PUT would refuse;
    analyze is not strict, because reporting those mistakes is its job."""
    try:
        model = parse_model(dsl)
    except DSLParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except _BAD as exc:
        raise HTTPException(status_code=422, detail=f"invalid model ({type(exc).__name__})")
    if strict and (errors := validate_references(model)):
        raise HTTPException(status_code=422, detail="; ".join(errors))
    return model


async def _stored(db: AsyncSession, namespace: str, seq: int) -> AuthorizationModel:
    row = await _version(db, namespace, seq)
    try:
        return AuthorizationModel.from_dict(json.loads(row.model_json))
    except _BAD as exc:
        raise HTTPException(status_code=422, detail=f"stored version is invalid ({type(exc).__name__})")


async def _pair(db: AsyncSession, body: ModelReviewRequest) -> tuple[AuthorizationModel, AuthorizationModel]:
    if (body.to_version is None) == (body.dsl is None):
        raise HTTPException(status_code=422, detail="provide exactly one of to_version or dsl")
    if body.from_version is not None:
        before = await _stored(db, body.namespace, body.from_version)
    else:
        before = await store_for(db).get_model(body.namespace) or AuthorizationModel()
    if body.dsl is not None:
        after = _parse_dsl(body.dsl, strict=True)
    else:
        after = await _stored(db, body.namespace, body.to_version)
    return before, after


@router.post("/analyze")
async def analyze(body: ModelReviewRequest, db: AsyncSession = Depends(get_db),
                  user=Depends(require_fga_admin)):
    store = store_for(db)
    if body.dsl is not None:
        model = _parse_dsl(body.dsl, strict=False)
    elif body.to_version is not None:
        model = await _stored(db, body.namespace, body.to_version)
    else:
        model = await store.get_model(body.namespace)
    findings = [] if model is None else analyze_model(model, await store.list_policies(body.namespace))
    summary = {s: sum(1 for f in findings if f.severity == s) for s in ("error", "warning", "info")}
    return success_response("FGA.MODEL.ANALYZE",
                            {"findings": [f.to_dict() for f in findings], "summary": summary})


@router.post("/diff")
async def diff(body: ModelReviewRequest, db: AsyncSession = Depends(get_db),
               user=Depends(require_fga_admin)):
    before, after = await _pair(db, body)
    return success_response("FGA.MODEL.DIFF", fga_impact.diff(before.to_dict(), after.to_dict()))


@router.post("/impact")
async def impact(body: ModelReviewRequest, db: AsyncSession = Depends(get_db),
                 user=Depends(require_fga_admin)):
    before, after = await _pair(db, body)
    data = await fga_impact.access_impact(store_for(db), body.namespace, before, after)
    return success_response("FGA.MODEL.IMPACT", data)
