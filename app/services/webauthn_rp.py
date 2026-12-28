"""Server-side WebAuthn relying-party identity.

SECURITY: the RP ID and origin of every WebAuthn ceremony come from server
configuration (settings.app_url), never from the client. A client-chosen RP ID
or origin would let a caller register or assert a credential for a domain it
controls and present it to Bastionary. The REST routes and the command API
both use these helpers, so the two paths cannot drift apart.
"""

import base64
import json
from urllib.parse import urlparse

from utils.errors import AuthError, BastionError

from config import get_settings


def server_rp_id() -> str:
    """The RP ID (effective domain), taken from settings.app_url."""
    hostname = urlparse(get_settings().app_url).hostname
    if not hostname:
        # Refuse rather than fall back to a default a client could exploit.
        raise BastionError("CONFIG_ERROR", "Server WebAuthn config error: BASTION_APP_URL has no hostname", 500)
    return hostname


def server_rp_origin() -> str:
    """The canonical origin of a registration ceremony (settings.app_url)."""
    return get_settings().app_url


def allowed_origins() -> set[str]:
    """Origins accepted in clientDataJSON.origin of a login assertion."""
    settings = get_settings()
    hostname = server_rp_id()
    origins = {settings.app_url, f"https://{hostname}", f"https://www.{hostname}"}
    origins.update(o for o in (getattr(settings, "webauthn_allowed_origins", None) or ()) if o)
    return origins


def assertion_origin(response: dict) -> str:
    """Return the origin reported in an assertion, if it is one we serve.

    Raises AuthError when clientDataJSON is missing, unreadable, or names an
    origin outside allowed_origins().
    """
    try:
        encoded = response["response"]["clientDataJSON"]
        encoded += "=" * (-len(encoded) % 4)
        origin = json.loads(base64.urlsafe_b64decode(encoded)).get("origin", "")
    except Exception:
        origin = ""
    if not isinstance(origin, str) or origin not in allowed_origins():
        raise AuthError(f"WebAuthn origin not permitted: {origin!r}")
    return origin
