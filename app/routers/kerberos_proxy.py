"""Kerberos / SPNEGO Negotiate proxy.

A real GSSAPI bridge requires the ``gssapi`` Python binding plus a
properly configured KDC, service principal, and keytab on the host. Those
dependencies are NOT in ``requirements.txt`` and are non-trivial to add to
a managed VPS deploy without operator coordination — see the report.

What this module does provide today (real, not faked):
- Parses the inbound ``Authorization: Negotiate <base64>`` header per
  RFC 4559 §4.
- Returns a proper ``WWW-Authenticate: Negotiate`` 401 challenge when no
  ticket is presented (RFC 4559 §5).
- Validates that the supplied opaque token is well-formed base64 (any
  non-base64 garbage is rejected with 400).
- Does NOT attempt to decode the GSSAPI/SPNEGO blob — that requires a real
  KDC round-trip and is intentionally left as a stub flagged in the
  status response so dashboards can show ``gssapi_available: false``.
"""

from __future__ import annotations

import base64
import binascii

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from middleware.auth import require_superadmin
from utils.errors import AuthError, ValidationError, success_response

router = APIRouter(prefix="/kerberos-proxy", tags=["kerberos_proxy"])

try:  # pragma: no cover — optional native dep
    import gssapi  # type: ignore[import-untyped]

    _GSSAPI_AVAILABLE = True
except ImportError:  # pragma: no cover
    gssapi = None  # type: ignore[assignment]
    _GSSAPI_AVAILABLE = False


def _parse_negotiate_header(raw: str | None) -> bytes | None:
    if not raw:
        return None
    parts = raw.split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "negotiate":
        return None
    try:
        return base64.b64decode(parts[1].strip(), validate=True)
    except (binascii.Error, ValueError):
        raise ValidationError("malformed Negotiate token")


@router.post("/negotiate")
async def negotiate(request: Request, response: Response, _user=Depends(require_superadmin)) -> dict:
    """SPNEGO Negotiate handshake endpoint (RFC 4559)."""
    token = _parse_negotiate_header(request.headers.get("authorization"))
    if token is None:
        response.status_code = 401
        response.headers["WWW-Authenticate"] = "Negotiate"
        return success_response(
            "KERBEROS_PROXY.NEGOTIATE",
            {"challenge_issued": True, "gssapi_available": _GSSAPI_AVAILABLE},
        )

    if not _GSSAPI_AVAILABLE:
        # Honest failure — do not pretend to validate a Kerberos ticket.
        raise HTTPException(
            status_code=501,
            detail={
                "code": "KERBEROS_NOT_IMPLEMENTED",
                "message": "gssapi binding not installed; Kerberos ticket validation unavailable",
            },
        )

    # pragma: no cover — only runs when gssapi is installed and KDC reachable
    try:
        creds = gssapi.Credentials(usage="accept")  # type: ignore[union-attr]
        ctx = gssapi.SecurityContext(creds=creds, usage="accept")  # type: ignore[union-attr]
        out_token = ctx.step(token)
        principal = str(ctx.initiator_name) if ctx.complete else None
    except gssapi.exceptions.GSSError as exc:  # type: ignore[union-attr]
        raise AuthError(str(exc)[:200]) from exc

    if out_token:
        response.headers["WWW-Authenticate"] = (
            "Negotiate " + base64.b64encode(out_token).decode("ascii")
        )
    return success_response(
        "KERBEROS_PROXY.NEGOTIATE",
        {"complete": ctx.complete, "principal": principal},
    )


@router.get("/status")
async def get_kerberos_proxy_status(_user=Depends(require_superadmin)) -> dict:
    return success_response(
        "KERBEROS_PROXY.STATUS",
        {
            "enabled": True,
            "version": "0.5.1-kerberos",
            "gssapi_available": _GSSAPI_AVAILABLE,
            "implementation": "rfc4559_negotiate_parser",
            "ticket_validation": "available" if _GSSAPI_AVAILABLE else "unavailable_no_gssapi",
        },
    )
