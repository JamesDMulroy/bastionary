"""Request body-size cap middleware — rejects oversized payloads (NXT-38, defense-in-depth).

Pure-ASGI so it can enforce a REAL byte cap on the streamed body, not just trust the
Content-Length header. A prior BaseHTTPMiddleware version only inspected Content-Length,
so a `Transfer-Encoding: chunked` request with no Content-Length bypassed the cap entirely
(security audit). This version fast-rejects an oversized Content-Length, and for
bodies without a declared length it buffers (bounded to the cap) and rejects once the
streamed bytes exceed the limit.
"""

import json
import os

_BODY_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _too_large_response():
    body = json.dumps({
        "ok": False,
        "error": {"code": "PAYLOAD_TOO_LARGE",
                  "message": "Request body exceeds the maximum allowed size"},
    }).encode("utf-8")
    return body


KEEP_STORAGE_PREFIX = "/api/keep/v1/storage/"


def _is_keep_upload(scope) -> bool:
    return scope.get("method") == "PUT" and scope.get("path", "").startswith(KEEP_STORAGE_PREFIX)


def _keep_max_object_bytes() -> int:
    from config import get_settings

    return get_settings().keep_max_object_bytes


class BodySizeLimitMiddleware:
    def __init__(self, app, max_bytes=None):
        self.app = app
        self.max_bytes = max_bytes or int(os.environ.get("BASTION_MAX_BODY_BYTES", "1048576"))

    async def _reject(self, send):
        body = _too_large_response()
        await send({
            "type": "http.response.start",
            "status": 413,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body})

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)

        headers = dict(scope.get("headers") or [])
        cl = headers.get(b"content-length")

        if _is_keep_upload(scope):
            # Keep storage streams the body itself and stops at its own per-object
            # cap, so it is not buffered here; only a declared length is checked.
            if cl is not None:
                try:
                    if int(cl) > _keep_max_object_bytes():
                        return await self._reject(send)
                except (ValueError, TypeError):
                    return await self._reject(send)
            return await self.app(scope, receive, send)
        if cl is not None:
            try:
                if int(cl) > self.max_bytes:
                    return await self._reject(send)
            except (ValueError, TypeError):
                # An unparsable Content-Length is refused, not waved through.
                return await self._reject(send)
            # Content-Length present and within cap — pass through untouched.
            return await self.app(scope, receive, send)

        # No declared length (e.g. chunked). Buffer the body up to the cap; reject the
        # moment it exceeds. Buffering is bounded by max_bytes, so this cannot itself OOM.
        # Every method is capped: a chunked body on GET or DELETE is still a body.

        buffered = []
        total = 0
        while True:
            message = await receive()
            if message["type"] != "http.request":
                buffered.append(message)
                break
            chunk = message.get("body", b"")
            total += len(chunk)
            if total > self.max_bytes:
                return await self._reject(send)
            buffered.append(message)
            if not message.get("more_body", False):
                break

        idx = 0

        async def replay():
            nonlocal idx
            if idx < len(buffered):
                msg = buffered[idx]
                idx += 1
                return msg
            return await receive()

        return await self.app(scope, replay, send)
