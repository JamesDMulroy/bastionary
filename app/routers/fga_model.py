"""FGA relation models: read, validate, replace, history and rollback.

GET  /fga/model                 the namespace's current model
PUT  /fga/model                 replace it (DSL or JSON); adds a version
POST /fga/model/validate        parse and check references, store nothing
GET  /fga/model/versions        history, newest first
GET  /fga/model/versions/{seq}  one stored version
POST /fga/model/rollback        make an old version current; adds a version

All routes are admin-only, like the FGA write commands: the model decides
what every check in the namespace answers. Each change writes its version row
and an audit entry in the same transaction as the model itself.
"""

import json

from authz_engine.dsl import DSLParseError, parse_model, to_dsl
from authz_engine.model import AuthorizationModel, validate_references
from authz_engine.persistence import ModelVersion
from database import get_db
from fastapi import APIRouter, Depends, HTTPException, Query
from middleware.auth import require_permission
from pydantic import BaseModel, Field
from services import fga_changes
from services.audit import log_command
from services.fga_service import store_for
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import public_message, success_response

router = APIRouter(prefix="/fga/model", tags=["fga"])
require_fga_admin = require_permission("sys.admin")

_NS = Query(default="default", min_length=1, max_length=128)


class PutModelRequest(BaseModel):
    dsl: str | None = Field(default=None, max_length=200_000)
    model: dict | None = None
    namespace: str = Field(default="default", min_length=1, max_length=128)
    notes: str | None = Field(default=None, max_length=512)


class ValidateModelRequest(BaseModel):
    dsl: str = Field(max_length=200_000)


class RollbackModelRequest(BaseModel):
    version: int
    namespace: str = Field(default="default", min_length=1, max_length=128)
    notes: str | None = Field(default=None, max_length=512)


def _describe(namespace: str, model: AuthorizationModel | None) -> dict:
    if model is None:
        return {"namespace": namespace, "schema": {}, "types": [], "dsl": ""}
    schema = model.to_dict()
    return {"namespace": namespace, "schema": schema,
            "types": list(schema.get("types", {})), "dsl": to_dsl(model)}


def _parse(body: PutModelRequest) -> AuthorizationModel:
    try:
        if body.dsl is not None:
            model = parse_model(body.dsl)
        elif body.model is not None:
            model = AuthorizationModel.from_dict(body.model)
        else:
            raise HTTPException(status_code=422, detail="provide either dsl or model")
    except DSLParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError) as exc:
        raise HTTPException(status_code=422, detail=f"invalid model json ({type(exc).__name__})")
    errors = validate_references(model)
    if errors:
        raise HTTPException(status_code=422, detail="; ".join(errors))
    return model


KEEP_VERSIONS = 200  # history kept per namespace; older versions are pruned


async def _prune_versions(db: AsyncSession, namespace: str) -> None:
    cutoff = (await db.execute(
        select(ModelVersion.seq).where(ModelVersion.namespace == namespace)
        .order_by(ModelVersion.seq.desc()).offset(KEEP_VERSIONS - 1).limit(1)
    )).scalar_one_or_none()
    if cutoff is not None:
        await db.execute(delete(ModelVersion).where(
            ModelVersion.namespace == namespace, ModelVersion.seq < cutoff))


async def _store(db: AsyncSession, user, namespace: str, model: AuthorizationModel,
                 notes: str | None, command: str, params: dict) -> dict:
    # Serialize before writing: a model that cannot round-trip is refused and
    # nothing is stored, so a later GET can never fail on it.
    try:
        described = _describe(namespace, model)
    except (ValueError, RecursionError) as exc:
        raise HTTPException(status_code=422, detail=f"invalid model json ({type(exc).__name__})")
    await store_for(db).put_model(namespace, model, session=db)
    db.add(ModelVersion(namespace=namespace, dsl_text=described["dsl"],
                        model_json=json.dumps(described["schema"]),
                        created_by=getattr(user, "id", None), notes=notes))
    await db.flush()
    await _prune_versions(db, namespace)
    op = "rollback" if command.endswith("ROLLBACK") else "put"
    await fga_changes.record(db, namespace=namespace, entity="model", op=op,
                             target=notes, actor=getattr(user, "id", None))
    described["consistency_token"] = await fga_changes.current_token(db)
    await log_command(db, command, "success", user_id=getattr(user, "id", None),
                      params={"namespace": namespace, **params})
    await db.commit()
    return described


async def _version(db: AsyncSession, namespace: str, seq: int) -> ModelVersion:
    row = await db.get(ModelVersion, seq)
    if row is None or row.namespace != namespace:
        raise HTTPException(status_code=404, detail=f"model version {seq} not found in namespace")
    return row


@router.get("")
async def get_model(namespace: str = _NS, db: AsyncSession = Depends(get_db),
                    user=Depends(require_fga_admin)):
    model = await store_for(db).get_model(namespace)
    return success_response("FGA.MODEL.GET", _describe(namespace, model))


@router.put("")
async def put_model(body: PutModelRequest, db: AsyncSession = Depends(get_db),
                    user=Depends(require_fga_admin)):
    model = _parse(body)
    data = await _store(db, user, body.namespace, model, body.notes, "FGA.MODEL.PUT", {})
    return success_response("FGA.MODEL.PUT", data)


@router.post("/validate")
async def validate_model(body: ValidateModelRequest, user=Depends(require_fga_admin)):
    try:
        model = parse_model(body.dsl)
    except DSLParseError as exc:
        return success_response("FGA.MODEL.VALIDATE", {"valid": False, "errors": [public_message(exc, "Invalid model")]})
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError) as exc:
        return success_response("FGA.MODEL.VALIDATE",
                                {"valid": False, "errors": [f"invalid model ({type(exc).__name__})"]})
    errors = validate_references(model)
    return success_response("FGA.MODEL.VALIDATE", {"valid": not errors, "errors": errors})


@router.get("/versions")
async def list_versions(namespace: str = _NS, limit: int = Query(default=50, ge=1, le=500),
                        db: AsyncSession = Depends(get_db), user=Depends(require_fga_admin)):
    rows = (await db.execute(
        select(ModelVersion).where(ModelVersion.namespace == namespace)
        .order_by(ModelVersion.seq.desc()).limit(limit)
    )).scalars().all()
    versions = [{"seq": r.seq, "namespace": r.namespace, "notes": r.notes,
                 "created_by": r.created_by,
                 "created_at": r.created_at.isoformat() if r.created_at else None} for r in rows]
    return success_response("FGA.MODEL.VERSIONS", {"versions": versions})


@router.get("/versions/{seq}")
async def get_version(seq: int, namespace: str = _NS, db: AsyncSession = Depends(get_db),
                      user=Depends(require_fga_admin)):
    row = await _version(db, namespace, seq)
    return success_response("FGA.MODEL.VERSION", {
        "seq": row.seq, "namespace": row.namespace, "notes": row.notes,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "dsl": row.dsl_text, "schema": json.loads(row.model_json),
    })


@router.post("/rollback")
async def rollback_model(body: RollbackModelRequest, db: AsyncSession = Depends(get_db),
                         user=Depends(require_fga_admin)):
    row = await _version(db, body.namespace, body.version)
    try:
        model = AuthorizationModel.from_dict(json.loads(row.model_json))
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError) as exc:
        raise HTTPException(status_code=422, detail=f"stored version is invalid ({type(exc).__name__})")
    notes = body.notes or f"rollback to v{body.version}"
    data = await _store(db, user, body.namespace, model, notes, "FGA.MODEL.ROLLBACK",
                        {"version": body.version})
    return success_response("FGA.MODEL.ROLLBACK", data)
