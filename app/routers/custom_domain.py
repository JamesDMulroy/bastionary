"""Custom-domain auth router.

Implements [PLANNED] Custom domain for auth pages.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from middleware.auth import require_user, require_superadmin
from models.user import User
from services import custom_domain as svc
from utils.errors import ForbiddenError, NotFoundError, ValidationError, success_response

router = APIRouter(prefix="/custom-domains", tags=["custom-domain", "tenant", "tls"])


def _tenant_for(user: User) -> str:
    return getattr(user, "org_id", None) or getattr(user, "tenant_id", None) or user.id


class RegisterIn(BaseModel):
    domain: str
    cert_provider: str = "letsencrypt"


class CertEventIn(BaseModel):
    domain: str
    status: str
    note: str | None = None


@router.get("")
async def list_domains(user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    return success_response(
        "CUSTOM_DOMAIN.LIST",
        {"tenant_id": tenant, "domains": svc.list_for_tenant(tenant)},
    )


@router.post("")
async def register_domain(body: RegisterIn, user: User = Depends(require_user)):
    tenant = _tenant_for(user)
    try:
        row = svc.register(tenant, body.domain, cert_provider=body.cert_provider)
    except ValueError:
        raise ValidationError("invalid domain or cert provider")
    return success_response("CUSTOM_DOMAIN.REGISTER", row)


@router.get("/{domain}")
async def get_domain(domain: str, user: User = Depends(require_user)):
    row = svc.get(domain)
    if row is None:
        raise NotFoundError("Domain", domain)
    if row["tenant_id"] != _tenant_for(user) and not getattr(user, "is_superadmin", False):
        raise ForbiddenError("not your domain")
    return success_response("CUSTOM_DOMAIN.GET", row)


@router.post("/{domain}/verify")
async def verify_domain(domain: str, user: User = Depends(require_user)):
    row = svc.get(domain)
    if row is None:
        raise NotFoundError("Domain", domain)
    if row["tenant_id"] != _tenant_for(user):
        raise ForbiddenError("not your domain")
    try:
        result = svc.verify(domain)
    except ValueError:
        raise ValidationError("domain verification failed")
    return success_response("CUSTOM_DOMAIN.VERIFY", result)


@router.delete("/{domain}")
async def delete_domain(domain: str, user: User = Depends(require_user)):
    removed = svc.remove(_tenant_for(user), domain)
    return success_response("CUSTOM_DOMAIN.REMOVE", {"removed": removed, "domain": domain})


@router.post("/cert-event")
async def cert_event(body: CertEventIn, _user: User = Depends(require_superadmin)):
    """Hook for ACM / Let's Encrypt cert pipeline callbacks."""
    try:
        row = svc.mark_cert_event(body.domain, status=body.status, note=body.note)
    except ValueError:
        raise ValidationError("invalid cert event")
    return success_response("CUSTOM_DOMAIN.CERT_EVENT", row)


@router.get("/lookup/{domain}")
async def lookup(domain: str):
    """Public resolver: ``login.acme.com`` -> ``tenant_id`` (verified only)."""
    tenant_id = svc.lookup_tenant_by_domain(domain)
    return success_response("CUSTOM_DOMAIN.LOOKUP", {"domain": domain, "tenant_id": tenant_id})
