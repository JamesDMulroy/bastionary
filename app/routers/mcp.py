"""
REST endpoints for MCP (Model Context Protocol) authorization.

POST   /mcp/clients              — Register an MCP client
GET    /mcp/clients              — List MCP clients
GET    /mcp/clients/{client_id}  — Get MCP client details
DELETE /mcp/clients/{client_id}  — Revoke MCP client
POST   /mcp/token                — Issue MCP access token (client credentials flow)
POST   /mcp/token/verify         — Verify an MCP token
POST   /mcp/token/revoke         — Revoke an MCP token by jti
GET    /mcp/tokens               — List tokens for a client
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from database import get_db
from middleware.auth import require_superadmin, require_user
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.mcp_auth as mcp_svc

router = APIRouter(prefix="/mcp", tags=["mcp"])


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class MCPClientRegisterRequest(BaseModel):
    name: str
    description: Optional[str] = None
    allowed_scopes: list[str] = ["tool.call"]
    capabilities: dict = {}

class MCPTokenRequest(BaseModel):
    client_id: str
    client_secret: str
    scopes: list[str] = ["tool.call"]
    subject: Optional[str] = None
    ttl_minutes: int = 60

class MCPTokenVerifyRequest(BaseModel):
    token: str

class MCPTokenRevokeRequest(BaseModel):
    jti: str

class MCPTokenListQuery(BaseModel):
    client_id: Optional[str] = None
    include_revoked: bool = False


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/clients")
async def register_mcp_client(
    body: MCPClientRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_superadmin),
):
    """Register a new MCP client (tool server). Superadmin only."""
    try:
        client, raw_secret = await mcp_svc.register_mcp_client(
            db,
            name=body.name,
            description=body.description,
            allowed_scopes=body.allowed_scopes,
            capabilities=body.capabilities,
        )
        await db.commit()
        data = {
            **mcp_svc._client_to_dict(client),
            "client_secret": raw_secret,
        }
        return success_response("MCP.CLIENT.REGISTER", data)
    except BastionError as e:
        return error_response("MCP.CLIENT.REGISTER", e.code, e.message)


@router.get("/clients")
async def list_mcp_clients(
    include_inactive: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    """List registered MCP clients."""
    try:
        clients = await mcp_svc.list_mcp_clients(db, include_inactive=include_inactive)
        return success_response("MCP.CLIENT.LIST", {"clients": clients, "total": len(clients)})
    except BastionError as e:
        return error_response("MCP.CLIENT.LIST", e.code, e.message)


@router.get("/clients/{client_id}")
async def get_mcp_client(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    """Get details of an MCP client."""
    try:
        client = await mcp_svc.get_mcp_client(db, client_id)
        return success_response("MCP.CLIENT.GET", mcp_svc._client_to_dict(client))
    except BastionError as e:
        return error_response("MCP.CLIENT.GET", e.code, e.message)


@router.delete("/clients/{client_id}")
async def revoke_mcp_client(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_superadmin),
):
    """Revoke an MCP client registration and all its tokens."""
    try:
        await mcp_svc.revoke_mcp_client(db, client_id)
        revoked_count = await mcp_svc.revoke_client_tokens(db, client_id)
        await db.commit()
        return success_response("MCP.CLIENT.REVOKE", {
            "revoked": True,
            "client_id": client_id,
            "tokens_revoked": revoked_count,
        })
    except BastionError as e:
        return error_response("MCP.CLIENT.REVOKE", e.code, e.message)


@router.post("/token")
async def issue_mcp_token(
    body: MCPTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    MCP client credentials flow: exchange client_id + client_secret for an access token.
    No user auth required — this is machine-to-machine.
    """
    try:
        result = await mcp_svc.issue_mcp_token(
            db,
            client_id=body.client_id,
            client_secret=body.client_secret,
            scopes=body.scopes,
            subject=body.subject,
            ttl_minutes=body.ttl_minutes,
        )
        await db.commit()
        return success_response("MCP.TOKEN.ISSUE", result)
    except BastionError as e:
        return error_response("MCP.TOKEN.ISSUE", e.code, e.message)


@router.post("/token/verify")
async def verify_mcp_token(
    body: MCPTokenVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify an MCP access token. No auth required — used by tool servers."""
    try:
        claims = await mcp_svc.verify_mcp_token(db, body.token)
        return success_response("MCP.TOKEN.VERIFY", {"valid": True, **claims})
    except BastionError as e:
        return error_response("MCP.TOKEN.VERIFY", e.code, e.message)


@router.post("/token/revoke")
async def revoke_mcp_token(
    body: MCPTokenRevokeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    """Revoke an MCP token by its jti."""
    try:
        await mcp_svc.revoke_mcp_token(db, body.jti)
        await db.commit()
        return success_response("MCP.TOKEN.REVOKE", {"revoked": True, "jti": body.jti})
    except BastionError as e:
        return error_response("MCP.TOKEN.REVOKE", e.code, e.message)


@router.get("/tokens")
async def list_mcp_tokens(
    client_id: Optional[str] = None,
    include_revoked: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    """List MCP tokens, optionally filtered by client_id."""
    try:
        tokens = await mcp_svc.list_mcp_tokens(
            db,
            client_id=client_id,
            include_revoked=include_revoked,
        )
        return success_response("MCP.TOKEN.LIST", {"tokens": tokens, "total": len(tokens)})
    except BastionError as e:
        return error_response("MCP.TOKEN.LIST", e.code, e.message)
