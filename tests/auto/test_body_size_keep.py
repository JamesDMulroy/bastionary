"""The global body cap must not block Keep uploads, which carry their own cap."""

import asyncio

from middleware.body_size_limit import BodySizeLimitMiddleware


async def _echo(scope, receive, send):
    size = 0
    while True:
        message = await receive()
        size += len(message.get("body", b""))
        if not message.get("more_body", False):
            break
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": str(size).encode()})


def _call(path, body, *, method="PUT", declare=True, chunks=1):
    app = BodySizeLimitMiddleware(_echo, max_bytes=1024 * 1024)
    headers = [(b"content-length", str(len(body)).encode())] if declare else []
    scope = {"type": "http", "method": method, "path": path, "headers": headers}
    step = max(1, len(body) // chunks)
    parts = [body[i:i + step] for i in range(0, len(body), step)] or [b""]
    queue = [
        {"type": "http.request", "body": part, "more_body": i < len(parts) - 1}
        for i, part in enumerate(parts)
    ]
    sent = []

    async def receive():
        return queue.pop(0)

    async def send(message):
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    return sent[0]["status"], (sent[1].get("body") if len(sent) > 1 else b"")


def test_keep_upload_over_global_cap_passes():
    status, body = _call("/api/keep/v1/storage/photos/a.png", b"x" * (2 * 1024 * 1024))
    assert status == 200
    assert body == str(2 * 1024 * 1024).encode()


def test_keep_upload_declared_over_object_cap_is_refused():
    app = BodySizeLimitMiddleware(_echo, max_bytes=1024 * 1024)
    too_big = str(25 * 1024 * 1024 + 1).encode()
    scope = {"type": "http", "method": "PUT", "path": "/api/keep/v1/storage/b/k",
             "headers": [(b"content-length", too_big)]}
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    assert sent[0]["status"] == 413


def test_keep_chunked_upload_is_left_to_the_router():
    status, _ = _call("/api/keep/v1/storage/b/k", b"y" * (3 * 1024 * 1024), declare=False, chunks=6)
    assert status == 200


def test_other_paths_keep_the_global_cap():
    big = b"z" * (2 * 1024 * 1024)
    assert _call("/api/keep/v1/sync/notes/delta", big, method="POST")[0] == 413
    assert _call("/api/keep/v1/storage/b/k", big, method="POST")[0] == 413
    assert _call("/api/other", big, declare=False, chunks=4)[0] == 413
