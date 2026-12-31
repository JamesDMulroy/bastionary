"""HIBP (Have I Been Pwned) breach check service.

Uses the k-anonymity range API at api.pwnedpasswords.com so the full
password hash is never transmitted.  Only the first 5 hex characters of
the SHA-1 hash are sent; matching is done locally.
"""

from __future__ import annotations

import hashlib
import logging

import httpx

logger = logging.getLogger("bastion.breached_password_db")

_HIBP_URL = "https://api.pwnedpasswords.com/range/{prefix}"
_TIMEOUT = 5.0


async def check_password_breach(password: str) -> bool:
    """Return True if *password* appears in any known breach.

    Uses k-anonymity: only the first 5 hex chars of SHA-1 are sent to HIBP.
    Returns False on any network or API error (fail open to avoid blocking users).
    """
    count = await get_breach_count(password)
    return count > 0


async def get_breach_count(password: str) -> int:
    """Return the number of times *password* has appeared in known breaches.

    Returns 0 if the password is clean or if the HIBP API is unavailable.
    """
    sha1 = hashlib.sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
    prefix = sha1[:5]
    suffix = sha1[5:]

    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            response = await client.get(
                _HIBP_URL.format(prefix=prefix),
                headers={"Add-Padding": "true"},
            )

        if response.status_code != 200:
            logger.warning("hibp_api_error status=%d", response.status_code)
            return 0

        for line in response.text.splitlines():
            if ":" not in line:
                continue
            line_suffix, _, count_str = line.partition(":")
            if line_suffix.upper() == suffix:
                try:
                    return int(count_str.strip())
                except ValueError:
                    return 1

        return 0

    except httpx.TimeoutException:
        logger.warning("hibp_api_timeout")
        return 0
    except Exception as exc:
        logger.warning("hibp_api_exception: %s", exc)
        return 0
