"""HaveIBeenPwned password breach integration using k-anonymity.

This module never sends full passwords or full hashes to HIBP. Only the
first 5 characters of the SHA-1 hash are sent.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

import httpx

HIBP_RANGE_URL = "https://api.pwnedpasswords.com/range/{prefix}"
USER_AGENT = "Bastionary/1.0 Password Check"


@dataclass(slots=True)
class HIBPResult:
    breached: bool
    count: int
    sha1_prefix: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "breached": self.breached,
            "count": self.count,
            "sha1_prefix": self.sha1_prefix,
        }


def sha1_password(password: str) -> str:
    return hashlib.sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest().upper()


async def check_password(password: str, timeout_s: float = 5.0) -> HIBPResult:
    sha1_hash = sha1_password(password)
    prefix = sha1_hash[:5]
    suffix = sha1_hash[5:]

    async with httpx.AsyncClient(timeout=timeout_s, headers={"User-Agent": USER_AGENT}) as client:
        response = await client.get(HIBP_RANGE_URL.format(prefix=prefix))
        response.raise_for_status()

    count = 0
    for line in response.text.splitlines():
        parts = line.strip().split(":", 1)
        if len(parts) != 2:
            continue
        if parts[0].upper() == suffix:
            try:
                count = int(parts[1])
            except ValueError:
                count = 1
            break

    return HIBPResult(breached=count > 0, count=count, sha1_prefix=prefix)
