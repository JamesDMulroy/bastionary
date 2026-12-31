"""Well-known endpoints — OAuth2 Authorization Server Metadata (RFC 8414) and JWKS.

Exposes:
  GET /.well-known/oauth-authorization-server   RFC 8414 AS metadata
  GET /.well-known/jwks.json                    JWKS public key set
  GET /.well-known/authzen-configuration        AuthZEN PDP metadata
  GET /.well-known/openid-configuration         OpenID Connect discovery, at the
                                                issuer root as the spec requires
"""
import services.jwt_keys as jwt_key_svc
from fastapi import APIRouter, Request

from config import get_settings
from routers.oidc import discovery as _oidc_discovery

router = APIRouter(tags=["well-known"])

# OpenID Connect Discovery 1.0 §4: clients fetch <issuer>/.well-known/openid-configuration.
# The issuer is the site root, so the document must be served here too, not only
# under /api/oidc. Same handler, same document.
router.add_api_route("/openid-configuration", _oidc_discovery, methods=["GET"])


def _base_url(request: Request) -> str:
    """Derive the issuer base URL from the incoming request."""
    s = get_settings()
    # Allow override via env
    issuer = getattr(s, "issuer_url", None)
    if issuer:
        return issuer.rstrip("/")
    # Fall back to request origin
    return str(request.base_url).rstrip("/")


@router.get("/oauth-authorization-server")
@router.get("/oauth-authorization-server/{path:path}")
async def oauth_authorization_server_metadata():
    """RFC 8414 OAuth 2.0 Authorization Server Metadata document.

    The same document as OpenID discovery, so the two can never disagree about
    where the endpoints are (RFC 8414 section 3 allows the OIDC fields).
    """
    return await _oidc_discovery()


@router.get("/jwks.json")
async def jwks_json():
    """JSON Web Key Set — public keys for JWT verification.

    Supports RS256 (RSA), ES256 (EC), and EdDSA (Ed25519) keys depending on
    which algorithms have been activated via BASTION_JWT_ALGORITHM.
    """
    return jwt_key_svc.get_jwks_document()


@router.get("/authzen-configuration")
async def authzen_configuration(request: Request):
    """OpenID AuthZEN PDP metadata: where the evaluation and search endpoints live."""
    base = _base_url(request)
    api = f"{base}/api/access/v1"
    return {
        "policy_decision_point": base,
        "access_evaluation_endpoint": f"{api}/evaluation",
        "access_evaluations_endpoint": f"{api}/evaluations",
        "search_subject_endpoint": f"{api}/search/subject",
        "search_resource_endpoint": f"{api}/search/resource",
        "search_action_endpoint": f"{api}/search/action",
    }
