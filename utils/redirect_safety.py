"""Open-redirect prevention: validate post-SSO return URLs against an origin allowlist."""
from urllib.parse import urlparse

from config import get_settings


def _origin(url):
    """Return 'scheme://host[:port]' for an http(s) URL, else None.

    Host is lowercased and the scheme default port (80/443) is dropped so
    that 'https://h' and 'https://h:443' compare equal.
    """
    if not url or not isinstance(url, str):
        return None
    try:
        p = urlparse(url)
    except (ValueError, TypeError):
        return None
    if p.scheme not in ('http', 'https'):
        return None
    host = (p.hostname or '').lower()
    if not host:
        return None
    try:
        port = p.port
    except ValueError:
        return None
    default = 443 if p.scheme == 'https' else 80
    netloc = host if port in (None, default) else host + ':' + str(port)
    return p.scheme + '://' + netloc


def is_safe_return_url(return_url, allowed_origins):
    """True only if return_url is an absolute http(s) URL whose origin is allowed."""
    origin = _origin(return_url)
    if origin is None:
        return False
    allowed = set()
    for o in allowed_origins or []:
        norm = _origin(o)
        if norm is not None:
            allowed.add(norm)
    return origin in allowed


def saml_return_url_allowlist(cfg):
    """Build the list of origins a SAML return_url may target for this app config."""
    settings = get_settings()
    allowed = list(settings.cors_origins) + list(settings.saml_allowed_return_origins)
    allowed.append(settings.app_url)
    sp_acs_url = getattr(cfg, 'sp_acs_url', None)
    if sp_acs_url:
        allowed.append(sp_acs_url)
    return allowed
