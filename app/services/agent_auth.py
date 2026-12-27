"""
Agent authentication service — service account / bot auth pattern.

Provides:
- Agent identity registration (named service accounts for AI agents / bots)
- Scoped API key issuance tied to agent identities
- Token validation with agent context
- Agent listing and revocation

Agents are first-class identities alongside human users.
They authenticate via API keys or short-lived JWTs but cannot perform
human-only operations (MFA setup, password change, etc.).
"""
import logging
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import String, Boolean, DateTime, JSON, ForeignKey, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from database import Base
from utils.errors import AuthError, ConflictError, NotFoundError, ValidationError
from utils.security import hash_token, create_access_token

logger = logging.getLogger("bastion.agent_auth")

# ---------------------------------------------------------------------------
# ORM Model
# ---------------------------------------------------------------------------

class AgentIdentity(Base):
    __tablename__ = "agent_identities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # Owning team / org (optional — global agents have no owner_team_id)
    owner_team_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    # Scopes granted to this agent (stored as JSON list of permission strings)
    scopes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # Current active API key (hashed); raw key is returned only at creation time
    api_key_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    api_key_prefix: Mapped[str | None] = mapped_column(String(16), nullable=True)  # e.g. "ba_ag_xxxxx" first 16 chars for display
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _generate_agent_api_key() -> tuple[str, str, str]:
    """Return (raw_key, hashed_key, prefix)."""
    raw = "ba_ag_" + secrets.token_urlsafe(40)
    prefix = raw[:16]
    hashed = hash_token(raw)
    return raw, hashed, prefix


def _agent_to_dict(agent: AgentIdentity) -> dict:
    return {
        "id": agent.id,
        "name": agent.name,
        "description": agent.description,
        "owner_team_id": agent.owner_team_id,
        "scopes": agent.scopes or [],
        "api_key_prefix": agent.api_key_prefix,
        "is_active": agent.is_active,
        "metadata": agent.metadata_json or {},
        "created_at": agent.created_at.isoformat() if agent.created_at else None,
        "last_used_at": agent.last_used_at.isoformat() if agent.last_used_at else None,
    }


# ---------------------------------------------------------------------------
# Service functions
# ---------------------------------------------------------------------------

async def register_agent(
    db: AsyncSession,
    name: str,
    description: str | None = None,
    owner_team_id: str | None = None,
    scopes: list[str] | None = None,
    metadata: dict | None = None,
) -> tuple[AgentIdentity, str]:
    """
    Register a new agent identity.
    Returns (agent, raw_api_key). The raw key is returned once and never stored.
    """
    name = name.strip()
    if not name:
        raise ValidationError("Agent name is required")

    existing = await db.execute(select(AgentIdentity).where(AgentIdentity.name == name))
    if existing.scalar_one_or_none():
        raise ConflictError(f"Agent '{name}' already exists")

    raw_key, hashed_key, prefix = _generate_agent_api_key()
    agent = AgentIdentity(
        name=name,
        description=description,
        owner_team_id=owner_team_id,
        scopes=scopes or [],
        api_key_hash=hashed_key,
        api_key_prefix=prefix,
        metadata_json=metadata or {},
    )
    db.add(agent)
    await db.flush()
    logger.info("agent_registered name=%s id=%s", agent.name, agent.id)
    return agent, raw_key


async def get_agent_by_id(db: AsyncSession, agent_id: str) -> AgentIdentity:
    result = await db.execute(select(AgentIdentity).where(AgentIdentity.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise NotFoundError("AgentIdentity", agent_id)
    return agent


async def list_agents(
    db: AsyncSession,
    owner_team_id: str | None = None,
    include_inactive: bool = False,
    page: int = 1,
    per_page: int = 50,
) -> dict:
    query = select(AgentIdentity)
    if not include_inactive:
        query = query.where(AgentIdentity.is_active == True)
    if owner_team_id:
        query = query.where(AgentIdentity.owner_team_id == owner_team_id)
    query = query.order_by(AgentIdentity.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    agents = result.scalars().all()
    return {
        "items": [_agent_to_dict(a) for a in agents],
        "total": len(agents),
        "page": page,
        "per_page": per_page,
    }


async def rotate_agent_key(db: AsyncSession, agent_id: str) -> tuple[AgentIdentity, str]:
    """Rotate API key for an agent. Returns (agent, new_raw_key)."""
    agent = await get_agent_by_id(db, agent_id)
    raw_key, hashed_key, prefix = _generate_agent_api_key()
    agent.api_key_hash = hashed_key
    agent.api_key_prefix = prefix
    await db.flush()
    logger.info("agent_key_rotated id=%s", agent.id)
    return agent, raw_key


async def deactivate_agent(db: AsyncSession, agent_id: str) -> AgentIdentity:
    agent = await get_agent_by_id(db, agent_id)
    agent.is_active = False
    await db.flush()
    logger.info("agent_deactivated id=%s name=%s", agent.id, agent.name)
    return agent


async def delete_agent(db: AsyncSession, agent_id: str) -> bool:
    agent = await get_agent_by_id(db, agent_id)
    await db.delete(agent)
    await db.flush()
    logger.info("agent_deleted id=%s name=%s", agent.id, agent.name)
    return True


async def validate_agent_token(db: AsyncSession, raw_api_key: str) -> dict[str, Any]:
    """
    Validate an agent API key.
    Returns agent context dict on success; raises AuthError on failure.
    """
    if not raw_api_key.startswith("ba_ag_"):
        raise AuthError("Invalid agent API key format")

    hashed = hash_token(raw_api_key)
    result = await db.execute(
        select(AgentIdentity).where(
            AgentIdentity.api_key_hash == hashed,
            AgentIdentity.is_active == True,
        )
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise AuthError("Invalid or revoked agent API key")

    # Update last_used_at without failing the request
    try:
        agent.last_used_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await db.flush()
    except Exception:
        logger.warning("agent_last_used_update_failed id=%s", agent.id)

    return {
        "agent_id": agent.id,
        "agent_name": agent.name,
        "scopes": agent.scopes or [],
        "owner_team_id": agent.owner_team_id,
        "is_agent": True,
    }


async def issue_agent_jwt(db: AsyncSession, agent_id: str, ttl_minutes: int = 60) -> dict:
    """
    Issue a short-lived JWT for an agent identity (alternative to API key).
    The JWT subject is "agent:{agent_id}" to distinguish from user JWTs.
    """
    agent = await get_agent_by_id(db, agent_id)
    if not agent.is_active:
        raise AuthError("Agent is deactivated")

    subject = f"agent:{agent.id}"
    # Its own token type: an agent is not a user, so this token never passes
    # the user bearer check (type "access") and needs no login session.
    token = create_access_token(subject, token_type="agent", expires_minutes=ttl_minutes)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in_seconds": ttl_minutes * 60,
        "agent_id": agent.id,
        "agent_name": agent.name,
        "scopes": agent.scopes or [],
    }


async def update_agent(
    db: AsyncSession,
    agent_id: str,
    description: str | None = None,
    scopes: list[str] | None = None,
    metadata: dict | None = None,
) -> AgentIdentity:
    agent = await get_agent_by_id(db, agent_id)
    if description is not None:
        agent.description = description
    if scopes is not None:
        agent.scopes = scopes
    if metadata is not None:
        existing_meta = agent.metadata_json or {}
        existing_meta.update(metadata)
        agent.metadata_json = existing_meta
    await db.flush()
    return agent
