"""gRPC server for Bastionary.

Provides:
- serve_grpc(host, port): asyncio entrypoint that starts a grpc.aio server,
  attaches BastionServicer + _AuthInterceptor, and awaits termination.
- BastionServicer: dict-in/dict-out implementation of the four RPCs declared
  in app/proto/bastion.proto (auth_check, audit_append, list_users,
  subscribe_events). Uses dict shapes for unit tests; once stubs are
  generated via `python -m grpc_tools.protoc`, swap dict types for the
  generated *Request/*Response classes.
- _AuthInterceptor: validates bearer-token in metadata 'authorization' for
  every RPC except auth_check (which itself authenticates the token).
- publish_event: helper used by other services to fan out events to
  subscribers of a given tenant.

Run-time wiring note:
    To compile the .proto stubs into Python:
        python -m grpc_tools.protoc -I app/proto \
            --python_out=app/grpc_stubs --grpc_python_out=app/grpc_stubs \
            app/proto/bastion.proto

Until that is added to the build, this module exposes the servicer class
for unit tests (dict in / dict out) but the actual RPC dispatch cannot be
wired without the generated stubs. The control-plane router
(app/routers/grpc_admin.py) returns 503 with this exact hint when stubs
are missing.
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import AsyncGenerator
from typing import ClassVar

logger = logging.getLogger("bastionary.grpc")

# tenant_id -> list of asyncio.Queue subscribers.
_EVENT_BROKER: dict[str, list[asyncio.Queue]] = {}


async def publish_event(tenant_id: str, event: dict) -> None:
    queues = _EVENT_BROKER.get(tenant_id, [])
    for q in queues:
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            logger.warning("subscriber queue full, dropping event for %s", tenant_id)


class BastionServicer:
    """Async gRPC servicer for Bastionary.

    Methods accept and return plain dicts so they are testable without the
    generated protobuf classes. Wire them to the protoc-generated stubs by
    converting at the boundary.
    """

    async def auth_check(self, token: str) -> dict:
        try:
            from app.middleware.auth import verify_bearer_token  # type: ignore
            claims = await verify_bearer_token(token)
        except ImportError:
            return {
                "valid": False,
                "user_id": "",
                "tenant_id": "",
                "roles": [],
                "expires_at": 0,
            }
        if not claims:
            return {
                "valid": False,
                "user_id": "",
                "tenant_id": "",
                "roles": [],
                "expires_at": 0,
            }
        return {
            "valid": True,
            "user_id": str(claims.get("sub", "")),
            "tenant_id": str(claims.get("tenant_id", "")),
            "roles": list(claims.get("roles", [])),
            "expires_at": int(claims.get("exp", 0)),
        }

    async def audit_append(
        self,
        tenant_id: str,
        actor: str,
        action: str,
        target: str,
        metadata: dict | None = None,
    ) -> dict:
        event_id = str(uuid.uuid4())
        stored = False
        try:
            from app.services.audit_chain import append_audit  # type: ignore
            await append_audit(
                tenant_id=tenant_id,
                actor=actor,
                action=action,
                target=target,
                metadata=metadata or {},
                event_id=event_id,
            )
            stored = True
        except ImportError:
            stored = False
        await publish_event(
            tenant_id,
            {
                "event_id": event_id,
                "tenant_id": tenant_id,
                "action": action,
                "timestamp": int(time.time()),
                "metadata": metadata or {},
            },
        )
        return {"event_id": event_id, "stored": stored}

    async def list_users(
        self, tenant_id: str, limit: int = 50, cursor: str = ""
    ) -> dict:
        limit = max(1, min(int(limit or 50), 500))
        try:
            from app.db import get_session  # type: ignore
            from sqlalchemy import select

            from app.models.user import User as UserRow  # type: ignore
            async with get_session() as session:
                stmt = select(UserRow).where(UserRow.tenant_id == tenant_id)
                if cursor:
                    stmt = stmt.where(UserRow.id > cursor)
                stmt = stmt.order_by(UserRow.id).limit(limit + 1)
                result = await session.execute(stmt)
                rows = list(result.scalars().all())
                next_cursor = ""
                if len(rows) > limit:
                    next_cursor = str(rows[limit - 1].id)
                    rows = rows[:limit]
                users = []
                for r in rows:
                    roles = getattr(r, "roles", None) or []
                    if isinstance(roles, str):
                        roles = [s.strip() for s in roles.split(",") if s.strip()]
                    created = getattr(r, "created_at", None)
                    created_ts = int(created.timestamp()) if created else 0
                    users.append(
                        {
                            "id": str(r.id),
                            "email": getattr(r, "email", "") or "",
                            "roles": list(roles),
                            "created_at": created_ts,
                        }
                    )
                return {"users": users, "next_cursor": next_cursor}
        except Exception as e:
            logger.warning("list_users failed: %s", e)
            return {"users": [], "next_cursor": ""}

    async def subscribe_events(self, tenant_id: str) -> AsyncGenerator[dict, None]:
        queue: asyncio.Queue = asyncio.Queue(maxsize=1024)
        _EVENT_BROKER.setdefault(tenant_id, []).append(queue)
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            try:
                _EVENT_BROKER.get(tenant_id, []).remove(queue)
            except ValueError:
                pass


def _make_auth_interceptor():
    """Build the auth interceptor lazily so this module imports without grpc.

    Returns None if grpc isn't installed; serve_grpc raises in that case.
    """
    try:
        import grpc  # type: ignore
        import grpc.aio  # type: ignore
    except ImportError:
        return None

    class _AuthInterceptor(grpc.aio.ServerInterceptor):  # type: ignore
        BYPASS: ClassVar[frozenset[str]] = frozenset({"/bastionary.v1.BastionAuth/AuthCheck"})

        async def intercept_service(self, continuation, handler_call_details):
            method = handler_call_details.method or ""
            if method in self.BYPASS:
                return await continuation(handler_call_details)
            metadata = dict(handler_call_details.invocation_metadata or [])
            auth = metadata.get("authorization", "")
            if not auth.lower().startswith("bearer "):
                async def _deny(request, context):
                    await context.abort(
                        grpc.StatusCode.UNAUTHENTICATED,
                        "missing or invalid authorization metadata",
                    )
                return grpc.aio.unary_unary_rpc_method_handler(_deny)
            token = auth.split(" ", 1)[1].strip()
            try:
                from app.middleware.auth import verify_bearer_token  # type: ignore
                claims = await verify_bearer_token(token)
            except Exception:
                claims = None
            if not claims:
                async def _deny(request, context):
                    await context.abort(
                        grpc.StatusCode.UNAUTHENTICATED, "invalid token"
                    )
                return grpc.aio.unary_unary_rpc_method_handler(_deny)
            return await continuation(handler_call_details)

    return _AuthInterceptor()


async def serve_grpc(host: str = "0.0.0.0", port: int = 50051) -> None:
    """Start the aio grpc server and await termination.

    Note: actual stub registration requires the protoc-generated
    bastion_pb2_grpc module, which is not present until the build runs
    `python -m grpc_tools.protoc` against app/proto/bastion.proto. This
    function therefore raises RuntimeError when the stubs are missing,
    making the failure obvious to operators.
    """
    try:
        import grpc  # type: ignore
        import grpc.aio  # type: ignore
    except ImportError as e:
        raise RuntimeError(
            "grpcio not installed; run `pip install grpcio grpcio-tools`"
        ) from e

    interceptor = _make_auth_interceptor()
    interceptors = [interceptor] if interceptor is not None else []
    server = grpc.aio.server(interceptors=interceptors)

    try:
        from app.grpc_stubs import bastion_pb2_grpc  # type: ignore
        bastion_pb2_grpc.add_BastionAuthServicer_to_server(  # type: ignore
            BastionServicer(), server
        )
    except ImportError as e:
        raise RuntimeError(
            "bastion_pb2_grpc stubs not generated; run "
            "`python -m grpc_tools.protoc -I app/proto "
            "--python_out=app/grpc_stubs --grpc_python_out=app/grpc_stubs "
            "app/proto/bastion.proto`"
        ) from e

    listen_addr = f"{host}:{port}"
    server.add_insecure_port(listen_addr)
    logger.info("gRPC server starting on %s", listen_addr)
    await server.start()
    try:
        await server.wait_for_termination()
    except asyncio.CancelledError:
        await server.stop(grace=5.0)
        raise
