"""Read a request body with a hard size cap (webhooks from payment providers)."""
from __future__ import annotations

from fastapi import Request


async def read_capped_body(request: Request, limit: int) -> bytes | None:
    """Return the raw body, or None when it is (or claims to be) over ``limit`` bytes.

    A chunked body declares no length, so the stream is counted while reading.
    """
    declared = request.headers.get("content-length", "")
    if declared and (not (declared.isascii() and declared.isdigit()) or int(declared) > limit):
        return None
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            return None
        chunks.append(chunk)
    return b"".join(chunks)
