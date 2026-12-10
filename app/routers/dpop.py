"""
REST endpoints for DPoP Token Binding (RFC 9449).

POST   /dpop/register        — Register a public JWK for DPoP binding
GET    /dpop/bindings        — List current user's DPoP bindings
DELETE /dpop/bindings/{id}   — Revoke a DPoP binding
POST   /dpop/verify          — Verify a DPoP proof header
GET    /dpop/thumbprint       — Compute JWK thumbprint (utility)
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from database import get_db
from middleware.auth import require_user
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.dpop_tokens as dpop_svc

router = APIRouter(prefix="/dpop", tags=["dpop"])


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class DPoPRegisterRequest(BaseModel):
    public_jwk: dict
    ttl_hours: int = 24
    agent_id: Optional[str] = None

class DPoPVerifyRequest(BaseModel):
    dpop_proof: str
    htm: str  # HTTP method e.g. "POST"
    htu: str  # HTTP URI e.g. "https://example.com/api/v1/execute"
    access_token: Optional[str] = None
    expected_jkt: Optional[str] = None

class ThumbprintRequest(BaseModel):
    public_jwk: dict


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/register")
async def register_dpop_binding(
    body: DPoPRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    """Register a DPoP public key binding for the current user."""
    try:
        binding = await dpop_svc.register_dpop_binding(
            db,
            public_jwk=body.public_jwk,
            user_id=str(current_user.id),
            agent_id=body.agent_id,
            ttl_hours=body.ttl_hours,
        )
        await db.commit()
        return success_response("DPOP.REGISTER", {
            "id": binding.id,
            "jkt": binding.jkt,
            "alg": binding.alg,
            "expires_at": binding.expires_at.isoformat() if binding.expires_at else None,
        })
    except BastionError as e:
        return error_response("DPOP.REGISTER", e.code, e.message)


@router.get("/bindings")
async def list_dpop_bindings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    """List DPoP key bindings for the current user."""
    try:
        bindings = await dpop_svc.list_bindings(db, user_id=str(current_user.id))
        return success_response("DPOP.LIST", {"bindings": bindings, "total": len(bindings)})
    except BastionError as e:
        return error_response("DPOP.LIST", e.code, e.message)


@router.delete("/bindings/{binding_id}")
async def revoke_dpop_binding(
    binding_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    """Revoke a DPoP key binding."""
    try:
        revoked = await dpop_svc.revoke_binding(db, binding_id)
        await db.commit()
        return success_response("DPOP.REVOKE", {"revoked": revoked, "binding_id": binding_id})
    except BastionError as e:
        return error_response("DPOP.REVOKE", e.code, e.message)


@router.post("/verify")
async def verify_dpop_proof(
    body: DPoPVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Verify a DPoP proof JWT.
    No auth required — used by resource servers to validate incoming DPoP proofs.
    """
    try:
        result = dpop_svc.verify_dpop_proof(
            proof_jwt=body.dpop_proof,
            htm=body.htm,
            htu=body.htu,
            access_token=body.access_token,
            expected_jkt=body.expected_jkt,
        )
        return success_response("DPOP.VERIFY", {"valid": True, **result})
    except BastionError as e:
        return error_response("DPOP.VERIFY", e.code, e.message)


@router.post("/thumbprint")
async def compute_thumbprint(body: ThumbprintRequest):
    """Utility: compute the JWK thumbprint (RFC 7638) for a given public JWK."""
    try:
        jkt = dpop_svc.compute_jwk_thumbprint(body.public_jwk)
        return success_response("DPOP.THUMBPRINT", {"jkt": jkt})
    except BastionError as e:
        return error_response("DPOP.THUMBPRINT", e.code, e.message)
