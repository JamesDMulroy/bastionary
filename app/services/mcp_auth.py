"""
MCP Protocol Authorization Service — Model Context Protocol support.

The Model Context Protocol (MCP) allows AI models to call external tools
via a standardised JSON-RPC 2.0 protocol. This service handles:

  - MCP client registration (tool servers register their capabilities)
  - MCP token issuance (short-lived HS256 JWTs for tool calls)
  - MCP token verification with scope enforcement
  - Per-client scope management and revocation
  - Audit log of tool call authorizations

Reference: https://modelcontextprotocol.io/specification
"""
import logging
import secrets
import time
import uuid
from datetime import datetime, timedelta, timezone

from utils import jwt_codec as jwt
from utils.jwt_codec import JWTError
from sqlalchemy import String, Boolean, DateTime, JSON, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from config import get_settings
from database import Base
from utils.errors import AuthError, NotFoundError, ValidationError

logger = logging.getLogger("bastion.mcp_auth")

# ---------------------------------------------------------------------------
# ORM Models
# ---------------------------------------------------------------------------

class MCPClient(Base):
    """Registered MCP tool server / client."""
    __tablename__ = "mcp_clients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, default=lambda: "mcp_" + secrets.token_urlsafe(24))
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # Allowed scopes this client may request (JSON list of strings)
    allowed_scopes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # Hashed client secret for confidential clients
    client_secret_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    client_secret_prefix: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # Tool capabilities declared by this client
    capabilities: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class MCPToken(Base):
    """Issued MCP access tokens (for revocation tracking)."""
    __tablename__ = "mcp_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id: Mapped[str] = mapped_column(String(64), index=True)
    jti: Mapped[str] = mapped_column(String(64), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    # Scopes granted in this token
    scopes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # Subject: user_id or agent_id on whose behalf this token acts
    subject: Mapped[str | None] = mapped_column(String(128), nullable=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _settings():
    return get_settings()


def _mcp_secret() -> str:
    """Derive an MCP-specific secret from JWT_SECRET with a domain separator."""
    return _settings().jwt_secret + ":mcp"


def _hash_secret(raw: str) -> str:
    from utils.security import hash_token
    return hash_token(raw)


def _client_to_dict(client: MCPClient) -> dict:
    return {
        "id": client.id,
        "client_id": client.client_id,
        "name": client.name,
        "description": client.description,
        "allowed_scopes": client.allowed_scopes or [],
        "capabilities": client.capabilities or {},
        "client_secret_prefix": client.client_secret_prefix,
        "is_active": client.is_active,
        "created_at": client.created_at.isoformat() if client.created_at else None,
    }


# ---------------------------------------------------------------------------
# Client management
# ---------------------------------------------------------------------------

async def register_mcp_client(
    db: AsyncSession,
    name: str,
    description: str | None = None,
    allowed_scopes: list[str] | None = None,
    capabilities: dict | None = None,
) -> tuple[MCPClient, str]:
    """
    Register a new MCP client.
    Returns (client, raw_client_secret).
    """
    name = name.strip()
    if not name:
        raise ValidationError("MCP client name is required")

    raw_secret = "mcp_secret_" + secrets.token_urlsafe(40)
    prefix = raw_secret[:16]
    hashed = _hash_secret(raw_secret)

    client = MCPClient(
        name=name,
        description=description,
        allowed_scopes=allowed_scopes or ["tool.call"],
        client_secret_hash=hashed,
        client_secret_prefix=prefix,
        capabilities=capabilities or {},
    )
    db.add(client)
    await db.flush()
    logger.info("mcp_client_registered name=%s client_id=%s", client.name, client.client_id)
    return client, raw_secret


async def get_mcp_client(db: AsyncSession, client_id: str) -> MCPClient:
    result = await db.execute(
        select(MCPClient).where(MCPClient.client_id == client_id, MCPClient.is_active == True)
    )
    client = result.scalar_one_or_none()
    if not client:
        raise NotFoundError("MCPClient", client_id)
    return client


async def list_mcp_clients(db: AsyncSession, include_inactive: bool = False) -> list[dict]:
    query = select(MCPClient)
    if not include_inactive:
        query = query.where(MCPClient.is_active == True)
    result = await db.execute(query.order_by(MCPClient.created_at.desc()))
    clients = result.scalars().all()
    return [_client_to_dict(c) for c in clients]


async def revoke_mcp_client(db: AsyncSession, client_id: str) -> bool:
    result = await db.execute(select(MCPClient).where(MCPClient.client_id == client_id))
    client = result.scalar_one_or_none()
    if not client:
        raise NotFoundError("MCPClient", client_id)
    client.is_active = False
    await db.flush()
    logger.info("mcp_client_revoked client_id=%s", client_id)
    return True


# ---------------------------------------------------------------------------
# Token issuance and verification
# ---------------------------------------------------------------------------

async def issue_mcp_token(
    db: AsyncSession,
    client_id: str,
    client_secret: str,
    scopes: list[str] | None = None,
    subject: str | None = None,
    ttl_minutes: int = 60,
) -> dict:
    """
    Authenticate an MCP client with its secret and issue an access token.
    """
    result = await db.execute(
        select(MCPClient).where(MCPClient.client_id == client_id, MCPClient.is_active == True)
    )
    client = result.scalar_one_or_none()
    if not client:
        raise AuthError("Invalid MCP client credentials")

    if client.client_secret_hash != _hash_secret(client_secret):
        raise AuthError("Invalid MCP client credentials")

    # Enforce scope subset
    allowed = set(client.allowed_scopes or ["tool.call"])
    requested = set(scopes or ["tool.call"])
    granted = list(requested & allowed)
    if not granted:
        raise AuthError(f"No allowed scopes in request. Client allows: {sorted(allowed)}")

    jti = str(uuid.uuid4())
    now_dt = datetime.now(timezone.utc).replace(tzinfo=None)
    expires_dt = now_dt + timedelta(minutes=ttl_minutes)
    now_ts = int(time.time())

    claims = {
        "iss": "bastionary",
        "sub": subject or client_id,
        "client_id": client_id,
        "scopes": granted,
        "jti": jti,
        "iat": now_ts,
        "exp": now_ts + ttl_minutes * 60,
        "mcp": True,
    }
    token = jwt.encode(claims, _mcp_secret(), algorithm="HS256")

    # Persist token for revocation tracking
    token_record = MCPToken(
        client_id=client_id,
        jti=jti,
        scopes=granted,
        subject=subject or client_id,
        issued_at=now_dt,
        expires_at=expires_dt,
    )
    db.add(token_record)
    await db.flush()

    logger.info("mcp_token_issued client_id=%s jti=%s scopes=%s", client_id, jti, granted)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": ttl_minutes * 60,
        "scope": " ".join(granted),
        "client_id": client_id,
        "jti": jti,
    }


async def verify_mcp_token(db: AsyncSession, token: str) -> dict:
    """
    Verify an MCP access token.
    Returns claims dict on success; raises AuthError on failure.
    """
    try:
        claims = jwt.decode(token, _mcp_secret(), algorithms=["HS256"])
    except JWTError as exc:
        raise AuthError(f"Invalid MCP token: {exc}") from exc

    if not claims.get("mcp"):
        raise AuthError("Token is not an MCP token")

    jti = claims.get("jti")
    if not jti:
        raise AuthError("MCP token missing jti")

    # Check revocation
    result = await db.execute(
        select(MCPToken).where(MCPToken.jti == jti)
    )
    record = result.scalar_one_or_none()
    if record and record.revoked:
        raise AuthError("MCP token has been revoked")

    return {
        "client_id": claims.get("client_id"),
        "sub": claims.get("sub"),
        "scopes": claims.get("scopes", []),
        "jti": jti,
        "exp": claims.get("exp"),
        "mcp": True,
    }


async def revoke_mcp_token(db: AsyncSession, jti: str) -> bool:
    """Revoke a specific MCP token by jti."""
    result = await db.execute(select(MCPToken).where(MCPToken.jti == jti))
    record = result.scalar_one_or_none()
    if not record:
        raise NotFoundError("MCPToken", jti)
    record.revoked = True
    record.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    logger.info("mcp_token_revoked jti=%s", jti)
    return True


async def revoke_client_tokens(db: AsyncSession, client_id: str) -> int:
    """Revoke all active tokens for an MCP client. Returns count revoked."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    result = await db.execute(
        select(MCPToken).where(MCPToken.client_id == client_id, MCPToken.revoked == False)
    )
    tokens = result.scalars().all()
    count = 0
    for t in tokens:
        t.revoked = True
        t.revoked_at = now
        count += 1
    await db.flush()
    logger.info("mcp_client_tokens_revoked client_id=%s count=%d", client_id, count)
    return count


async def list_mcp_tokens(
    db: AsyncSession,
    client_id: str | None = None,
    include_revoked: bool = False,
) -> list[dict]:
    query = select(MCPToken)
    if client_id:
        query = query.where(MCPToken.client_id == client_id)
    if not include_revoked:
        query = query.where(MCPToken.revoked == False)
    query = query.order_by(MCPToken.issued_at.desc())
    result = await db.execute(query)
    tokens = result.scalars().all()
    return [
        {
            "id": t.id,
            "client_id": t.client_id,
            "jti": t.jti,
            "scopes": t.scopes or [],
            "subject": t.subject,
            "issued_at": t.issued_at.isoformat() if t.issued_at else None,
            "expires_at": t.expires_at.isoformat() if t.expires_at else None,
            "revoked": t.revoked,
        }
        for t in tokens
    ]
