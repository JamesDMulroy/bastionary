"""Nested organizations — hierarchical org structure with parent/child relationships."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from middleware.auth import require_user
from models.user import User
from models.organization import Organization
from services.organization import require_org_owner
from utils.errors import BastionError, NotFoundError, ValidationError, api_error, error_response, success_response

router = APIRouter(prefix="/organizations", tags=["organizations"])


class CreateOrgRequest(BaseModel):
    name: str
    slug: str
    parent_id: str | None = None
    metadata: dict | None = None


class UpdateOrgRequest(BaseModel):
    name: str | None = None
    slug: str | None = None
    metadata: dict | None = None


@router.post("/create")
async def create_org(
    body: CreateOrgRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Create an organization, optionally nested under a parent."""
    try:
        # Validate parent exists
        if body.parent_id:
            parent = await db.execute(select(Organization).where(Organization.id == body.parent_id))
            if not parent.scalar_one_or_none():
                raise NotFoundError("Parent organization", body.parent_id)

        # Check slug uniqueness
        existing = await db.execute(select(Organization).where(Organization.slug == body.slug))
        if existing.scalar_one_or_none():
            raise ValidationError(f"Slug '{body.slug}' already taken")

        org = Organization(
            name=body.name,
            slug=body.slug,
            owner_id=user.id,
            parent_id=body.parent_id,
            metadata_json=body.metadata,
        )
        db.add(org)
        await db.flush()
        await db.refresh(org)

        return success_response("ORG.CREATE", {
            "id": org.id,
            "name": org.name,
            "slug": org.slug,
            "parent_id": org.parent_id,
        })
    except BastionError as e:
        return error_response("ORG.CREATE", e.code, e.message)


@router.get("/list")
async def list_orgs(
    parent_id: str | None = Query(None),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List organizations, optionally filtered by parent."""
    try:
        query = select(Organization)
        if parent_id:
            await require_org_owner(db, parent_id, user)
            query = query.where(Organization.parent_id == parent_id)
        else:
            query = query.where(Organization.parent_id.is_(None))  # Top-level only
        if not getattr(user, "is_superadmin", False):
            query = query.where(Organization.owner_id == str(user.id))
        result = await db.execute(query.order_by(Organization.name))
        orgs = result.scalars().all()
        return success_response("ORG.LIST", {
            "organizations": [
                {"id": o.id, "name": o.name, "slug": o.slug, "parent_id": o.parent_id}
                for o in orgs
            ]
        })
    except BastionError as e:
        return api_error("ORG.LIST", e)


@router.get("/{org_id}")
async def get_org(
    org_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Get an organization with its children."""
    try:
        org = await require_org_owner(db, org_id, user)

        # Get children
        child_query = select(Organization).where(Organization.parent_id == org_id)
        if not getattr(user, "is_superadmin", False):
            child_query = child_query.where(Organization.owner_id == str(user.id))
        children_result = await db.execute(child_query)
        children = children_result.scalars().all()

        return success_response("ORG.GET", {
            "id": org.id,
            "name": org.name,
            "slug": org.slug,
            "parent_id": org.parent_id,
            "metadata": org.metadata_json,
            "children": [{"id": c.id, "name": c.name, "slug": c.slug} for c in children],
        })
    except BastionError as e:
        return api_error("ORG.GET", e)


@router.get("/{org_id}/hierarchy")
async def get_hierarchy(
    org_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the full hierarchy path from root to this org."""
    try:
        await require_org_owner(db, org_id, user)
        path = []
        current_id: str | None = org_id
        visited = set()

        while current_id and current_id not in visited:
            visited.add(current_id)
            result = await db.execute(select(Organization).where(Organization.id == current_id))
            org = result.scalar_one_or_none()
            if not org:
                break
            path.append({"id": org.id, "name": org.name, "slug": org.slug})
            current_id = org.parent_id

        path.reverse()
        return success_response("ORG.HIERARCHY", {"path": path, "depth": len(path)})
    except BastionError as e:
        return api_error("ORG.HIERARCHY", e)
