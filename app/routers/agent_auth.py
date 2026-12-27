"""
REST endpoints for AI Agent authentication.

POST   /agent-auth/agents           — Register a new agent identity
GET    /agent-auth/agents           — List agents
GET    /agent-auth/agents/{id}      — Get agent details
PATCH  /agent-auth/agents/{id}      — Update agent
POST   /agent-auth/agents/{id}/rotate-key  — Rotate API key
POST   /agent-auth/agents/{id}/deactivate  — Deactivate agent
DELETE /agent-auth/agents/{id}      — Delete agent
POST   /agent-auth/agents/{id}/token       — Issue short-lived JWT for agent
POST   /agent-auth/validate         — Validate an agent API key
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from database import get_db
from middleware.auth import require_superadmin, require_user
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.agent_auth as agent_svc

router = APIRouter(prefix="/agent-auth", tags=["agent-auth"])


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class AgentRegisterRequest(BaseModel):
    name: str
    description: Optional[str] = None
    owner_team_id: Optional[str] = None
    scopes: list[str] = []
    metadata: dict = {}

class AgentUpdateRequest(BaseModel):
    description: Optional[str] = None
    scopes: Optional[list[str]] = None
    metadata: Optional[dict] = None

class AgentTokenRequest(BaseModel):
    ttl_minutes: int = Field(60, ge=1, le=1440)

class ValidateKeyRequest(BaseModel):
    api_key: str

class AgentListQuery(BaseModel):
    owner_team_id: Optional[str] = None
    include_inactive: bool = False
    page: int = 1
    per_page: int = 50


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/agents")
async def register_agent(
    body: AgentRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_superadmin),
):
    try:
        agent, raw_key = await agent_svc.register_agent(
            db,
            name=body.name,
            description=body.description,
            owner_team_id=body.owner_team_id,
            scopes=body.scopes,
            metadata=body.metadata,
        )
        await db.commit()
        data = {**agent_svc._agent_to_dict(agent), "api_key": raw_key}
        return success_response("AGENT.REGISTER", data)
    except BastionError as e:
        return error_response("AGENT.REGISTER", e.code, e.message)


@router.get("/agents")
async def list_agents(
    owner_team_id: Optional[str] = None,
    include_inactive: bool = False,
    page: int = 1,
    per_page: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    try:
        result = await agent_svc.list_agents(
            db,
            owner_team_id=owner_team_id,
            include_inactive=include_inactive,
            page=page,
            per_page=per_page,
        )
        return success_response("AGENT.LIST", result)
    except BastionError as e:
        return error_response("AGENT.LIST", e.code, e.message)


@router.get("/agents/{agent_id}")
async def get_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_user),
):
    try:
        agent = await agent_svc.get_agent_by_id(db, agent_id)
        return success_response("AGENT.GET", agent_svc._agent_to_dict(agent))
    except BastionError as e:
        return error_response("AGENT.GET", e.code, e.message)


@router.patch("/agents/{agent_id}")
async def update_agent(
    agent_id: str,
    body: AgentUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_superadmin),
):
    try:
        agent = await agent_svc.update_agent(
            db,
            agent_id=agent_id,
            description=body.description,
            scopes=body.scopes,
            metadata=body.metadata,
        )
        await db.commit()
        return success_response("AGENT.UPDATE", agent_svc._agent_to_dict(agent))
    except BastionError as e:
        return error_response("AGENT.UPDATE", e.code, e.message)


@router.post("/agents/{agent_id}/rotate-key")
async def rotate_agent_key(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_superadmin),
):
    try:
        agent, raw_key = await agent_svc.rotate_agent_key(db, agent_id)
        await db.commit()
        data = {**agent_svc._agent_to_dict(agent), "api_key": raw_key}
        return success_response("AGENT.ROTATE_KEY", data)
    except BastionError as e:
        return error_response("AGENT.ROTATE_KEY", e.code, e.message)


@router.post("/agents/{agent_id}/deactivate")
async def deactivate_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_superadmin),
):
    try:
        agent = await agent_svc.deactivate_agent(db, agent_id)
        await db.commit()
        return success_response("AGENT.DEACTIVATE", agent_svc._agent_to_dict(agent))
    except BastionError as e:
        return error_response("AGENT.DEACTIVATE", e.code, e.message)


@router.delete("/agents/{agent_id}")
async def delete_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_superadmin),
):
    try:
        await agent_svc.delete_agent(db, agent_id)
        await db.commit()
        return success_response("AGENT.DELETE", {"deleted": True, "agent_id": agent_id})
    except BastionError as e:
        return error_response("AGENT.DELETE", e.code, e.message)


@router.post("/agents/{agent_id}/token")
async def issue_agent_token(
    agent_id: str,
    body: AgentTokenRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_superadmin),
):
    try:
        result = await agent_svc.issue_agent_jwt(db, agent_id, ttl_minutes=body.ttl_minutes)
        return success_response("AGENT.ISSUE_TOKEN", result)
    except BastionError as e:
        return error_response("AGENT.ISSUE_TOKEN", e.code, e.message)


@router.post("/validate")
async def validate_agent_key(
    body: ValidateKeyRequest,
    db: AsyncSession = Depends(get_db),
):
    """Validate an agent API key. No auth required — used by services to self-verify."""
    try:
        ctx = await agent_svc.validate_agent_token(db, body.api_key)
        return success_response("AGENT.VALIDATE", {"valid": True, **ctx})
    except BastionError as e:
        return error_response("AGENT.VALIDATE", e.code, e.message)
