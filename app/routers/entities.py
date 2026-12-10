"""Entities router — per-tenant arbitrary JSON entity CRUD.

Implements [PLANNED] Entity CRUD basics + Entity permissions
(non-human actors: servers, sensors, services).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_superadmin
from models.entity import Entity
from models.user import User
from utils.errors import NotFoundError, api_error, error_response, success_response

router = APIRouter(prefix="/entities", tags=["entities", "iam"])


class EntityCreate(BaseModel):
    entity_type: str
    name: str
    tenant_id: str = "default"
    data: dict = {}


class EntityUpdate(BaseModel):
    name: str | None = None
    entity_type: str | None = None
    data: dict | None = None


def _serialize(e: Entity) -> dict:
    return {
        "id": e.id,
        "tenant_id": e.tenant_id,
        "entity_type": e.entity_type,
        "name": e.name,
        "data": e.data or {},
        "created_by": e.created_by,
        "created_at": e.created_at.isoformat() if e.created_at else None,
        "updated_at": e.updated_at.isoformat() if e.updated_at else None,
    }


def _can_read_entity(user: User, e: Entity) -> bool:
    return bool(getattr(user, "is_superadmin", False) or e.created_by == str(user.id))


@router.post("")
async def create_entity(
    body: EntityCreate,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    e = Entity(
        tenant_id=body.tenant_id,
        entity_type=body.entity_type,
        name=body.name,
        data=body.data or {},
        created_by=user.id,
    )
    db.add(e)
    await db.commit()
    await db.refresh(e)
    return success_response("ENTITY.CREATE", _serialize(e))


@router.get("")
async def list_entities(
    tenant_id: str = Query("default"),
    entity_type: str | None = Query(None, description="Filter by type"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Entity).where(Entity.tenant_id == tenant_id)
    if not user.is_superadmin:
        stmt = stmt.where(Entity.created_by == str(user.id))
    if entity_type:
        stmt = stmt.where(Entity.entity_type == entity_type)
    stmt = stmt.order_by(Entity.created_at.desc()).limit(limit).offset(offset)
    rows = (await db.execute(stmt)).scalars().all()
    return success_response(
        "ENTITY.LIST",
        {
            "entities": [_serialize(e) for e in rows],
            "count": len(rows),
            "tenant_id": tenant_id,
            "entity_type": entity_type,
        },
    )


@router.get("/{entity_id}")
async def get_entity(
    entity_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    e = await db.get(Entity, entity_id)
    if not e:
        return error_response("ENTITY.GET", "NOT_FOUND", f"Entity {entity_id} not found")
    if not _can_read_entity(user, e):
        return api_error("ENTITY.GET", NotFoundError("Entity", entity_id))
    return success_response("ENTITY.GET", _serialize(e))


@router.patch("/{entity_id}")
async def update_entity(
    entity_id: str,
    body: EntityUpdate,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    e = await db.get(Entity, entity_id)
    if not e:
        return error_response("ENTITY.UPDATE", "NOT_FOUND", f"Entity {entity_id} not found")
    if not _can_read_entity(user, e):
        return api_error("ENTITY.UPDATE", NotFoundError("Entity", entity_id))
    patch = body.model_dump(exclude_none=True)
    for k, v in patch.items():
        setattr(e, k, v)
    await db.commit()
    await db.refresh(e)
    return success_response("ENTITY.UPDATE", _serialize(e))


@router.delete("/{entity_id}")
async def delete_entity(
    entity_id: str,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    e = await db.get(Entity, entity_id)
    if not e:
        return error_response("ENTITY.DELETE", "NOT_FOUND", f"Entity {entity_id} not found")
    await db.delete(e)
    await db.commit()
    return success_response("ENTITY.DELETE", {"deleted": True, "id": entity_id})


@router.get("/types/index")
async def entity_type_index(
    tenant_id: str = Query("default"),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return per-type counts within a tenant — implements `index by type`."""
    stmt = select(Entity.entity_type, Entity.id).where(Entity.tenant_id == tenant_id)
    if not user.is_superadmin:
        stmt = stmt.where(Entity.created_by == str(user.id))
    rows = (await db.execute(stmt)).all()
    counts: dict[str, int] = {}
    for entity_type, _eid in rows:
        counts[entity_type] = counts.get(entity_type, 0) + 1
    return success_response(
        "ENTITY.TYPES.INDEX",
        {"tenant_id": tenant_id, "types": counts, "total": len(rows)},
    )
