"""
SSRF prevention utilities for outbound URL validation, including
DNS-rebinding (TOCTOU) safe connection pinning.
"""

import ipaddress
import socket
import urllib.parse

import httpx

BLOCKED_EXTRA = {'169.254.169.254', 'fd00:ec2::254'}

def _ip_is_blocked(ip_str: str) -> bool:
    # Belt-and-suspenders: explicitly block known cloud metadata endpoints even
    # if the stdlib classification flags below ever miss them.
    if ip_str in BLOCKED_EXTRA:
        return True
    try:
        addr = ipaddress.ip_address(ip_str)
        if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved or addr.is_multicast or addr.is_unspecified:
            return True
        elif addr.version == 6 and addr.ipv4_mapped is not None:
            m = addr.ipv4_mapped
            if m.is_private or m.is_loopback or m.is_link_local or m.is_reserved:
                return True
    except ValueError:
        return False
    return False

def _resolve_all_ips(host: str) -> list[str]:
    try:
        res = socket.getaddrinfo(host, None)
        return [r[4][0] for r in res]
    except (socket.gaierror, OSError):
        return []

def is_host_blocked(host: str) -> bool:
    h = host.lower()
    if h == 'localhost':
        return True
    try:
        ipaddress.ip_address(host)
        return _ip_is_blocked(host)
    except ValueError:
        ips = _resolve_all_ips(host)
        if not ips:
            return True
        return any(_ip_is_blocked(ip) for ip in ips)

def resolve_validated_ips(host: str) -> list[str]:
    """Resolve the host ONCE and return the validated IP set so callers can pin
    to it. Raises ValueError if the host is unresolvable or any resolved IP is
    internal/loopback/link-local/metadata. Resolving once and pinning the result
    closes the TOCTOU/DNS-rebinding window where the host re-resolves to an
    internal IP between validation and fetch."""
    if host.lower() == 'localhost':
        raise ValueError('SSRF: blocked target localhost')
    try:
        ipaddress.ip_address(host)
        is_literal_ip = True
    except ValueError:
        is_literal_ip = False
    if is_literal_ip:
        if _ip_is_blocked(host):
            raise ValueError('SSRF: blocked target ' + host)
        return [host]
    ips = _resolve_all_ips(host)
    if not ips:
        raise ValueError('SSRF: cannot resolve host ' + host)
    if any(_ip_is_blocked(ip) for ip in ips):
        raise ValueError('SSRF: blocked target ' + host)
    return ips

def validate_outbound_url(url: str, *, require_https: bool = False) -> list[str]:
    parsed = urllib.parse.urlparse(url)
    scheme = (parsed.scheme or '').lower()
    allowed = (scheme == 'https') if require_https else (scheme in ('http', 'https'))
    if not allowed:
        raise ValueError('SSRF: scheme not allowed: ' + (parsed.scheme or '<none>'))
    host = parsed.hostname
    if not host:
        raise ValueError('SSRF: missing host')
    # Returns the validated IP list (callers may ignore it; back-compat preserved
    # since it still raises ValueError on blocked targets).
    return resolve_validated_ips(host)

def validate_redirect_uri(uri: str) -> None:
    if (urllib.parse.urlparse(uri).scheme or '').lower() != 'https':
        raise ValueError('SSRF: only https:// URIs are allowed')
    validate_outbound_url(uri, require_https=True)
    return None

class _PinnedTransport(httpx.AsyncHTTPTransport):
    """httpx transport that closes the DNS-rebinding/TOCTOU window.

    On every hop (including redirect hops, since httpx re-invokes the transport
    per redirect) it validates the request host, resolves it to a public IP
    once, and REWRITES the connection target to that IP literal so httpcore
    connects straight to the validated address and performs NO independent
    second DNS lookup. The original hostname is preserved in the Host header
    (already set by httpx) and pushed into the 'sni_hostname' request extension
    so TLS SNI and certificate verification still validate against the real
    hostname -- verification is NEVER disabled.

    Residual risk note: validation resolves the host and the SAME validated IP
    is what we connect to, so there is no gap between the checked IP and the
    connected IP. If a hostname has multiple A records we pin to the first
    validated one.
    """

    async def handle_async_request(self, request):
        host = request.url.host
        # If the host is already an IP literal, validate it directly.
        try:
            ipaddress.ip_address(host)
            is_literal = True
        except ValueError:
            is_literal = False
        if is_literal:
            if _ip_is_blocked(host):
                raise ValueError('SSRF: blocked target ' + host)
            return await super().handle_async_request(request)
        # Hostname: resolve+validate ONCE, then pin to that exact IP.
        ips = resolve_validated_ips(host)
        pinned_ip = ips[0]
        # Preserve TLS SNI + cert verification against the real hostname.
        request.extensions = dict(request.extensions or {})
        request.extensions.setdefault('sni_hostname', host)
        # Rewrite the connection target to the validated IP literal so httpcore
        # connects directly with no second DNS resolution. The Host header
        # (already the real hostname) is left untouched.
        request.url = request.url.copy_with(host=pinned_ip)
        return await super().handle_async_request(request)

def pinned_async_client(url: str, *, require_https: bool = False, **client_kwargs) -> httpx.AsyncClient:
    """Return an httpx.AsyncClient whose transport pins every connection to a
    validated public IP, closing the DNS-rebinding/TOCTOU SSRF window.

    `url` is validated up front (raises ValueError containing 'SSRF' on a
    blocked target). The returned client re-validates and re-pins on every
    request and every redirect hop via _PinnedTransport, so it is safe to set
    follow_redirects=True: redirects to internal/loopback/link-local/metadata
    hosts are rejected, legitimate cross-host redirects to PUBLIC hosts work.
    TLS certificate verification is preserved (SNI is pinned to the real
    hostname); it is never disabled.
    """
    validate_outbound_url(url, require_https=require_https)
    transport = _PinnedTransport()
    return httpx.AsyncClient(transport=transport, **client_kwargs)


def redirect_host_is_blocked(location: str) -> bool:
    """Return True if a redirect Location resolves to an internal/blocked host.

    Helper for callers that do NOT follow redirects automatically but still
    want to fail-closed on a 3xx pointing at an internal target.
    """
    try:
        validate_outbound_url(location)
        return False
    except ValueError:
        return True
