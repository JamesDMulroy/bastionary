
import services.org_activity as org_activity_svc
from database import get_db
from fastapi import APIRouter, Depends, Query, Request
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel, Field
from services.organization import add_domain as svc_add_domain
from services.organization import (
    create_org,
    delete_org,
    list_orgs,
    require_org_owner,
    update_org,
)
from services.organization import get_ancestors as svc_get_ancestors
from services.organization import get_children as svc_get_children
from services.organization import verify_domain as svc_verify_domain
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import BastionError, api_error, error_response, success_response

router = APIRouter(prefix="/organizations", tags=["organizations"])


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1)
    slug: str = Field(..., min_length=1)
    parent_id: str | None = None

class OrganizationUpdate(BaseModel):
    name: str | None = Field(None, min_length=1)
    slug: str | None = Field(None, min_length=1)
    parent_id: str | None = None

class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    parent_id: str | None = None
    children_count: int = 0

class DomainResponse(BaseModel):
    id: int
    domain: str
    verified: bool

@router.post("/")
async def create_organization(
    org_data: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    try:
        org = await create_org(org_data.name, org_data.slug, db, parent_id=org_data.parent_id, owner_id=user.id)
        return success_response("ORGANIZATION.CREATE", org)
    except BastionError as e:
        return error_response("ORGANIZATION.CREATE", e.code, e.message)

@router.get("/")
async def list_organizations(
    parent_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    try:
        owner_id = None if getattr(user, "is_superadmin", False) else str(user.id)
        orgs = await list_orgs(db, parent_id=parent_id, owner_id=owner_id)
        return success_response("ORGANIZATION.LIST", orgs)
    except BastionError as e:
        return error_response("ORGANIZATION.LIST", e.code, e.message)

@router.get("/{id}")
async def get_organization(
    id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    try:
        org = await require_org_owner(db, str(id), user)
        return success_response("ORGANIZATION.GET", org)
    except BastionError as e:
        return api_error("ORGANIZATION.GET", e)

@router.put("/{id}")
async def update_organization(
    id: str,
    org_data: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    try:
        await require_org_owner(db, str(id), user)
        org = await update_org(id, org_data.model_dump(exclude_unset=True), db)
        return success_response("ORGANIZATION.UPDATE", org)
    except BastionError as e:
        return api_error("ORGANIZATION.UPDATE", e)

@router.delete("/{id}")
async def delete_organization(
    id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    try:
        await delete_org(id, db)
        return success_response("ORGANIZATION.DELETE", {"message": "Organization deleted"})
    except BastionError as e:
        return error_response("ORGANIZATION.DELETE", e.code, e.message)

@router.get("/{id}/children")
async def get_children_route(
    id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    try:
        await require_org_owner(db, str(id), user)
        children = await svc_get_children(id, db)
        return success_response("ORGANIZATION.GET_CHILDREN", children)
    except BastionError as e:
        return api_error("ORGANIZATION.GET_CHILDREN", e)

@router.get("/{id}/ancestors")
async def get_ancestors_route(
    id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    try:
        await require_org_owner(db, str(id), user)
        ancestors = await svc_get_ancestors(id, db)
        return success_response("ORGANIZATION.GET_ANCESTORS", ancestors)
    except BastionError as e:
        return api_error("ORGANIZATION.GET_ANCESTORS", e)

@router.post("/{id}/domains")
async def add_domain_route(
    id: str,
    domain: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    try:
        org_domain = await svc_add_domain(id, domain, db)
        return success_response("ORGANIZATION.ADD_DOMAIN", org_domain)
    except BastionError as e:
        return error_response("ORGANIZATION.ADD_DOMAIN", e.code, e.message)

@router.post("/domains/{domain_id}/verify")
async def verify_domain_route(
    domain_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    try:
        await svc_verify_domain(domain_id, db)
        return success_response("ORGANIZATION.VERIFY_DOMAIN", {"message": "Domain verified"})
    except BastionError as e:
        return error_response("ORGANIZATION.VERIFY_DOMAIN", e.code, e.message)


@router.get("/{id}/activity")
async def get_org_activity(
    id: str,
    event: str | None = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    """List activity events for an organization."""
    try:
        await require_org_owner(db, str(id), user)
        result = await org_activity_svc.list_org_activity(
            db, id, event=event, page=page, per_page=per_page
        )
        return success_response("ORGANIZATION.ACTIVITY", result)
    except BastionError as e:
        return api_error("ORGANIZATION.ACTIVITY", e)


class OrgEventBody(BaseModel):
    event: str = Field(..., min_length=1, max_length=64)
    target_type: str | None = None
    target_id: str | None = None
    metadata: dict | None = None


@router.post("/{id}/activity")
async def record_org_event(
    id: str,
    body: OrgEventBody,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    """Record a custom activity event for an organization."""
    try:
        await require_org_owner(db, str(id), user)
        ip = get_client_ip(request, default=None)
        await org_activity_svc.log_org_event(
            db, org_id=id, event=body.event,
            actor_id=str(user.id),
            target_type=body.target_type,
            target_id=body.target_id,
            metadata=body.metadata,
            ip_address=ip,
        )
        return success_response("ORGANIZATION.ACTIVITY.RECORD", {"org_id": id, "event": body.event})
    except BastionError as e:
        return api_error("ORGANIZATION.ACTIVITY.RECORD", e)
