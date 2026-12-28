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
async def oauth_authorization_server_metadata(request: Request):
    """RFC 8414 OAuth 2.0 Authorization Server Metadata document."""
    base = _base_url(request)
    api = f"{base}/api/v1"
    s = get_settings()
    alg = s.jwt_algorithm

    # Determine supported algorithms including EdDSA if available
    signing_algs = [alg] if alg != "HS256" else []
    if "RS256" not in signing_algs:
        signing_algs.append("RS256")
    if "ES256" not in signing_algs:
        signing_algs.append("ES256")
    if "EdDSA" not in signing_algs:
        signing_algs.append("EdDSA")

    return {
        "issuer": base,
        "authorization_endpoint": f"{api}/oidc/authorize",
        "token_endpoint": f"{api}/oidc/token",
        "jwks_uri": f"{base}/.well-known/jwks.json",
        "registration_endpoint": f"{api}/oidc/clients",
        "userinfo_endpoint": f"{api}/oidc/userinfo",
        "introspection_endpoint": f"{api}/oidc/introspect",
        "revocation_endpoint": f"{api}/oidc/revoke",
        "pushed_authorization_request_endpoint": f"{api}/oauth/par",
        "end_session_endpoint": f"{api}/oidc/logout",
        "response_types_supported": ["code", "token", "id_token", "code token", "code id_token"],
        "response_modes_supported": ["query", "fragment", "form_post"],
        "grant_types_supported": [
            "authorization_code",
            "implicit",
            "refresh_token",
            "client_credentials",
            "urn:ietf:params:oauth:grant-type:device_code",
            "urn:ietf:params:oauth:grant-type:jwt-bearer",
        ],
        "token_endpoint_auth_methods_supported": [
            "client_secret_basic",
            "client_secret_post",
            "private_key_jwt",
            "none",
        ],
        "token_endpoint_auth_signing_alg_values_supported": ["RS256", "ES256", "EdDSA"],
        "id_token_signing_alg_values_supported": signing_algs,
        "scopes_supported": [
            "openid", "profile", "email", "offline_access",
            "read", "write", "admin",
        ],
        "claims_supported": [
            "sub", "iss", "aud", "exp", "iat", "jti", "nbf",
            "name", "email", "email_verified", "picture",
            "given_name", "family_name", "locale", "zoneinfo",
            "org_id", "roles", "permissions", "azp",
        ],
        "code_challenge_methods_supported": ["S256"],
        "require_pkce": True,
        "require_pushed_authorization_requests": False,
        "dpop_signing_alg_values_supported": ["ES256", "RS256", "EdDSA"],
        "introspection_endpoint_auth_methods_supported": [
            "client_secret_basic", "client_secret_post",
        ],
        "revocation_endpoint_auth_methods_supported": [
            "client_secret_basic", "client_secret_post",
        ],
        "subject_types_supported": ["public", "pairwise"],
        "op_policy_uri": f"{base}/privacy",
        "op_tos_uri": f"{base}/terms",
        "service_documentation": f"{base}/docs",
        "ui_locales_supported": ["en"],
        "claims_parameter_supported": False,
        "request_parameter_supported": False,
        "request_uri_parameter_supported": True,
        "require_request_uri_registration": False,
    }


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
