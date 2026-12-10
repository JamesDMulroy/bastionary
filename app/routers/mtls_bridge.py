"""Mutual-TLS bridge endpoint.

Real implementation: when Bastionary is fronted by Caddy / nginx terminating
mTLS, the reverse proxy forwards the client certificate (PEM, URL-encoded)
in a header. RFC 9440 standardises ``Client-Cert``; many deployments use
``X-SSL-Client-Cert`` (Caddy/nginx) or ``X-Forwarded-Client-Cert``
(Envoy/Istio). This module extracts and parses that cert with
``cryptography`` (already a dependency) and returns the verified subject,
issuer, SAN, and fingerprint. No fake data is ever returned — if no cert
is present the endpoint returns 401.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
from typing import Any
from urllib.parse import unquote

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.x509.oid import ExtensionOID
from fastapi import APIRouter, Depends, Request

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import AuthError, success_response

router = APIRouter(prefix="/mtls-bridge", tags=["mtls_bridge"])

# Headers in priority order. Caddy uses {tls_client_certificate_pem}, nginx
# uses $ssl_client_escaped_cert (URL-encoded PEM), Envoy uses XFCC.
_CERT_HEADERS = (
    "client-cert",            # RFC 9440
    "x-ssl-client-cert",      # nginx / Caddy
    "x-forwarded-client-cert",  # Envoy / Istio (XFCC)
)


def _decode_pem_header(raw: str) -> bytes | None:
    """Best-effort decode of common reverse-proxy cert header encodings."""
    candidate = raw.strip()
    if not candidate:
        return None
    # nginx $ssl_client_escaped_cert is URL-encoded
    if "%" in candidate:
        candidate = unquote(candidate)
    if "BEGIN CERTIFICATE" in candidate:
        return candidate.encode("ascii")
    # RFC 9440: structured field, single base64-encoded DER wrapped in :...:
    candidate = candidate.strip(":")
    try:
        return base64.b64decode(candidate, validate=True)
    except (binascii.Error, ValueError):
        return None


def _parse_xfcc(raw: str) -> bytes | None:
    """Envoy XFCC: ``Cert="-----BEGIN..."`` or ``Hash=...;Cert=...``."""
    for part in raw.split(";"):
        kv = part.strip()
        if kv.lower().startswith("cert="):
            value = kv[5:].strip().strip('"')
            return _decode_pem_header(value)
    return None


def _load_peer_cert(request: Request) -> x509.Certificate | None:
    for header in _CERT_HEADERS:
        raw = request.headers.get(header)
        if not raw:
            continue
        if header == "x-forwarded-client-cert":
            data = _parse_xfcc(raw)
        else:
            data = _decode_pem_header(raw)
        if not data:
            continue
        try:
            if data.startswith(b"-----BEGIN"):
                return x509.load_pem_x509_certificate(data)
            return x509.load_der_x509_certificate(data)
        except ValueError:
            continue
    return None


def _cert_to_dict(cert: x509.Certificate) -> dict[str, Any]:
    der = cert.public_bytes(serialization.Encoding.DER)
    sha256 = hashlib.sha256(der).hexdigest()
    sha1 = hashlib.sha1(der).hexdigest()  # noqa: S324  fingerprint, not crypto
    sans: list[str] = []
    try:
        san_ext = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME)
        sans = [str(g.value) for g in san_ext.value]
    except x509.ExtensionNotFound:
        pass
    return {
        "subject": cert.subject.rfc4514_string(),
        "issuer": cert.issuer.rfc4514_string(),
        "serial_hex": format(cert.serial_number, "x"),
        "not_before": cert.not_valid_before_utc.isoformat(),
        "not_after": cert.not_valid_after_utc.isoformat(),
        "fingerprint_sha256": sha256,
        "fingerprint_sha1": sha1,
        "subject_alt_names": sans,
        "signature_algorithm": cert.signature_algorithm_oid.dotted_string,
    }


@router.get("/peer-cert")
async def get_peer_cert(request: Request, user: User = Depends(require_superadmin)):
    """Return the parsed mTLS peer certificate from the reverse-proxy header."""
    cert = _load_peer_cert(request)
    if cert is None:
        raise AuthError("no client certificate present")
    return success_response("MTLS_BRIDGE.PEER_CERT", _cert_to_dict(cert))


@router.get("/status")
async def get_mtls_bridge_status(request: Request, user: User = Depends(require_superadmin)):
    cert = _load_peer_cert(request)
    return success_response(
        "MTLS_BRIDGE.STATUS",
        {
            "enabled": True,
            "version": "0.5.1-mtls",
            "supported_headers": list(_CERT_HEADERS),
            "peer_cert_present": cert is not None,
            "peer_cert_subject": cert.subject.rfc4514_string() if cert else None,
        },
    )
