"""PAR — Pushed Authorization Requests (RFC 9126).

POST /oauth/par — push authorization request, get back request_uri.
GET  /oauth/par/stats — diagnostic stats (superadmin only).
"""

from typing import Any

import services.par_service as par_svc
from fastapi import APIRouter, Depends, Request
from middleware.auth import require_superadmin
from pydantic import BaseModel
from utils.errors import error_response, internal_message, success_response

router = APIRouter(prefix="/oauth", tags=["par"])


class PARRequest(BaseModel):
    client_id: str
    response_type: str = "code"
    redirect_uri: str | None = None
    scope: str | None = None
    state: str | None = None
    nonce: str | None = None
    code_challenge: str | None = None
    code_challenge_method: str | None = "S256"
    audience: str | None = None
    # Allow any extra OAuth2 parameters
    extra: dict[str, Any] = {}


@router.post("/par")
async def pushed_authorization_request(body: PARRequest, request: Request):
    """RFC 9126 — Push authorization parameters, receive a request_uri.

    The returned request_uri is valid for 90 seconds and must be passed to
    the /oidc/authorize endpoint instead of the full parameter set.
    """
    params: dict[str, Any] = {
        "response_type": body.response_type,
        "redirect_uri": body.redirect_uri,
        "scope": body.scope,
        "state": body.state,
        "nonce": body.nonce,
        "code_challenge": body.code_challenge,
        "code_challenge_method": body.code_challenge_method,
        "audience": body.audience,
        **body.extra,
    }
    # Remove None values
    params = {k: v for k, v in params.items() if v is not None}

    try:
        result = par_svc.create_par_request(
            client_id=body.client_id,
            params=params,
            require_pkce=bool(body.code_challenge),
        )
        return success_response("PAR.CREATE", result)
    except Exception as exc:
        return error_response("PAR.CREATE", "PAR_ERROR", internal_message("PAR.CREATE", exc))


@router.get("/par/stats", dependencies=[Depends(require_superadmin)])
async def par_stats():
    """Return diagnostic stats for the PAR store."""
    return success_response("PAR.STATS", par_svc.get_par_stats())
