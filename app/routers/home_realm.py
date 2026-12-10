"""Home Realm Discovery routes — maps email domains to IdP configurations."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.home_realm as hrd_svc

router = APIRouter(prefix="/auth", tags=["auth", "sso"])


# ── Public endpoint ──────────────────────────────────────────────────────────

@router.get("/discover")
async def discover_realm(
    email: str = Query(..., description="Full email address to discover IdP for"),
    db: AsyncSession = Depends(get_db),
):
    """Home Realm Discovery — return the IdP to use for the given email domain.

    Returns an idp_type of 'password' when no mapping exists, signalling the
    client to fall back to standard email/password login.
    """
    try:
        result = await hrd_svc.discover(db, email=email)
        return success_response("AUTH.DISCOVER", result)
    except BastionError as e:
        return error_response("AUTH.DISCOVER", e.code, e.message)


# ── Admin management endpoints ───────────────────────────────────────────────

class DomainMappingBody(BaseModel):
    domain: str
    idp_type: str                    # saml | oidc | oauth2
    idp_config_id: str
    idp_metadata: dict | None = None


@router.get("/discover/mappings")
async def list_domain_mappings(
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """List all domain-to-IdP mappings. Superadmin only."""
    try:
        mappings = await hrd_svc.list_mappings(db)
        return success_response("AUTH.DISCOVER_LIST", {"mappings": mappings})
    except BastionError as e:
        return error_response("AUTH.DISCOVER_LIST", e.code, e.message)


@router.post("/discover/mappings")
async def create_domain_mapping(
    body: DomainMappingBody,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new domain-to-IdP mapping. Superadmin only."""
    try:
        result = await hrd_svc.create_mapping(
            db,
            domain=body.domain,
            idp_type=body.idp_type,
            idp_config_id=body.idp_config_id,
            idp_metadata=body.idp_metadata,
        )
        return success_response("AUTH.DISCOVER_CREATE", result)
    except BastionError as e:
        return error_response("AUTH.DISCOVER_CREATE", e.code, e.message)


@router.delete("/discover/mappings/{domain}")
async def delete_domain_mapping(
    domain: str,
    _admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Delete a domain-to-IdP mapping. Superadmin only."""
    try:
        result = await hrd_svc.delete_mapping(db, domain=domain)
        return success_response("AUTH.DISCOVER_DELETE", result)
    except BastionError as e:
        return error_response("AUTH.DISCOVER_DELETE", e.code, e.message)
