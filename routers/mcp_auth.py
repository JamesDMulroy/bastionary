"""REST routes for the MCP auth service.

Sprint follow-up #14 - thin read-only status surface backed by
`services.mcp_auth` (Model Context Protocol authentication helpers).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/mcp-auth", tags=["mcp_auth"])


@router.get("/status")
async def get_mcp_auth_status(user: User = Depends(require_superadmin)):
    """Return MCP auth service status."""
    return success_response(
        "MCP_AUTH.STATUS",
        await build_service_status_payload("mcp_auth"),
    )
