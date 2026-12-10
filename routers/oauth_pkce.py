"""OAuth 2.0 PKCE (RFC 7636) hardening for desktop-native clients.

Implements:
- ``POST /api/oauth-pkce/challenge`` — generates a verifier + S256 challenge.
- ``POST /api/oauth-pkce/verify``    — verifies a verifier against a challenge.
- ``POST /api/oauth-pkce/validate-redirect`` — RFC 8252 §7.3 loopback redirect
  URI check (http://127.0.0.1:<random_port> / http://[::1]:<port> /
  http://localhost:<port>) and native client detection.
- ``GET  /api/oauth-pkce/status``    — backwards-compatible status surface.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from typing import Literal
from urllib.parse import urlparse

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from middleware.auth import require_superadmin
from utils.errors import BastionError, success_response

router = APIRouter(prefix="/oauth-pkce", tags=["oauth_pkce"])

# RFC 7636 §4.1: code_verifier is 43..128 chars from the unreserved set.
_VERIFIER_MIN = 43
_VERIFIER_MAX = 128


def _b64url_nopad(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _make_verifier(length: int = 64) -> str:
    if not (_VERIFIER_MIN <= length <= _VERIFIER_MAX):
        raise ValueError("verifier length out of RFC 7636 bounds")
    # 32 random bytes -> 43 base64url chars; 48 -> 64 chars.
    raw = secrets.token_bytes(max(32, (length * 3) // 4 + 1))
    return _b64url_nopad(raw)[:length]


def _s256_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return _b64url_nopad(digest)


class ChallengeRequest(BaseModel):
    method: Literal["S256"] = "S256"  # plain is rejected — desktop-native hardening
    length: int = Field(default=64, ge=_VERIFIER_MIN, le=_VERIFIER_MAX)


class VerifyRequest(BaseModel):
    verifier: str = Field(min_length=_VERIFIER_MIN, max_length=_VERIFIER_MAX)
    challenge: str = Field(min_length=43, max_length=128)
    method: Literal["S256"] = "S256"


class RedirectValidateRequest(BaseModel):
    redirect_uri: str
    client_type: Literal["native", "web"] = "native"


def _is_loopback_native_redirect(uri: str) -> tuple[bool, str | None]:
    """RFC 8252 §7.3: native apps SHOULD use loopback IP redirect on a random port."""
    try:
        parsed = urlparse(uri)
    except ValueError:
        return False, "unparseable_uri"
    if parsed.scheme != "http":
        # https://localhost is also acceptable but uncommon for native loopback
        if parsed.scheme == "https" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
            pass
        else:
            return False, "scheme_not_http_loopback"
    host = (parsed.hostname or "").lower()
    if host not in {"127.0.0.1", "::1", "localhost"}:
        return False, "host_not_loopback"
    if parsed.port is None:
        # Per RFC 8252 §7.3, the auth server MUST allow any port.
        return False, "port_required_for_native_loopback"
    return True, None


def _is_private_use_uri(uri: str) -> bool:
    """RFC 8252 §7.1: private-use URI scheme like ``com.example.app:/oauth``."""
    try:
        scheme = urlparse(uri).scheme
    except ValueError:
        return False
    # Reverse-DNS-style scheme with a dot is the RFC 8252 recommendation.
    return bool(scheme) and "." in scheme and scheme not in {"http", "https"}


@router.post("/challenge")
async def create_challenge(req: ChallengeRequest, _user=Depends(require_superadmin)) -> dict:
    verifier = _make_verifier(req.length)
    challenge = _s256_challenge(verifier)
    return success_response(
        "OAUTH_PKCE.CHALLENGE",
        {"code_verifier": verifier, "code_challenge": challenge, "code_challenge_method": "S256"},
    )


@router.post("/verify")
async def verify_challenge(req: VerifyRequest, _user=Depends(require_superadmin)) -> dict:
    expected = _s256_challenge(req.verifier)
    valid = hmac.compare_digest(expected, req.challenge)
    if not valid:
        # Use the app's standard error envelope ({ok:false, command, error:{code,message}})
        # to match this router's success_response() responses (C7). The registered
        # BastionError handler renders it; no raw FastAPI {detail:...} envelope.
        raise BastionError("PKCE_MISMATCH", "code_verifier does not match challenge", 400)
    return success_response("OAUTH_PKCE.VERIFY", {"valid": True})


@router.post("/validate-redirect")
async def validate_redirect(req: RedirectValidateRequest, _user=Depends(require_superadmin)) -> dict:
    loopback_ok, loopback_err = _is_loopback_native_redirect(req.redirect_uri)
    private_use = _is_private_use_uri(req.redirect_uri)
    is_native = req.client_type == "native"
    valid = (loopback_ok or private_use) if is_native else not is_native
    return success_response(
        "OAUTH_PKCE.VALIDATE_REDIRECT",
        {
            "valid": valid,
            "loopback_native": loopback_ok,
            "private_use_scheme": private_use,
            "client_type": req.client_type,
            "reason": None if valid else (loopback_err or "redirect_not_acceptable"),
        },
    )


@router.get("/status")
async def get_oauth_pkce_status(_user=Depends(require_superadmin)) -> dict:
    return success_response(
        "OAUTH_PKCE.STATUS",
        {
            "enabled": True,
            "version": "0.5.1-pkce",
            "method": "S256",
            "plain_method_rejected": True,
            "loopback_redirect_supported": True,
            "private_use_scheme_supported": True,
        },
    )
