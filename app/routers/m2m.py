"""M2M (Machine-to-Machine) token endpoints.

POST /m2m/token         — issue M2M JWT (client credentials grant)
POST /m2m/introspect    — introspect M2M token
POST /m2m/revoke        — revoke M2M token by JTI
"""

import services.m2m_service as m2m_svc
from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import error_response, internal_message, success_response

router = APIRouter(prefix="/m2m", tags=["m2m"])


class M2MTokenRequest(BaseModel):
    client_id: str
    client_secret: str
    scopes: list[str] = ["read"]
    audience: str | None = None
    ttl_seconds: int = 3600


class M2MIntrospectRequest(BaseModel):
    token: str


class M2MRevokeRequest(BaseModel):
    jti: str


@router.post("/token")
async def issue_m2m_token(
    body: M2MTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Issue a service-to-service JWT using client credentials."""
    try:
        result = await m2m_svc.issue_m2m_token(
            db,
            client_id=body.client_id,
            client_secret=body.client_secret,
            scopes=body.scopes,
            audience=body.audience,
            ttl_seconds=body.ttl_seconds,
        )
        return success_response("M2M.TOKEN", result)
    except Exception as exc:
        return error_response("M2M.TOKEN", "M2M_ERROR", internal_message("M2M.TOKEN", exc))


@router.post("/introspect")
async def introspect_m2m_token(body: M2MIntrospectRequest):
    """Introspect an M2M access token."""
    result = m2m_svc.introspect_m2m_token(body.token)
    return success_response("M2M.INTROSPECT", result)


@router.post("/revoke")
async def revoke_m2m_token(
    body: M2MRevokeRequest,
    user=Depends(require_superadmin),
):
    """Revoke an M2M token by JTI."""
    revoked = m2m_svc.revoke_m2m_token(body.jti)
    return success_response("M2M.REVOKE", {"revoked": revoked, "jti": body.jti})
