"""REST control plane for the Bastionary gRPC server.

POST /grpc/start, POST /grpc/stop, GET /grpc/status, POST /grpc/publish-test.
All endpoints require admin role via app.middleware.auth.get_current_user.

Returns 503 with a clear hint when grpcio or the protoc-generated stubs
aren't installed.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

router = APIRouter(prefix="/grpc", tags=["grpc"])


_grpc_task: asyncio.Task | None = None
_grpc_started_at: datetime | None = None
_grpc_port: int = 50051


def _user_dependency():
    try:
        from middleware.auth import get_current_user  # type: ignore
        return get_current_user
    except ImportError:
        async def _stub():
            return None
        return _stub


_USER_DEPENDENCY = _user_dependency()


async def _admin_only(user: Any = Depends(_USER_DEPENDENCY)) -> Any:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthenticated"
        )
    roles = getattr(user, "roles", None) or []
    if isinstance(roles, str):
        roles = [r.strip() for r in roles.split(",") if r.strip()]
    if "admin" not in roles and not getattr(user, "is_admin", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="admin_role_required"
        )
    return user


def _check_grpc_available() -> None:
    try:
        import grpc  # type: ignore  # noqa: F401
    except ImportError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="grpc_not_installed: pip install grpcio grpcio-tools",
        ) from e
    try:
        from grpc_stubs import bastion_pb2_grpc  # type: ignore  # noqa: F401
    except ImportError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "grpc_stubs_missing: run "
                "`python -m grpc_tools.protoc -I app/proto "
                "--python_out=app/grpc_stubs --grpc_python_out=app/grpc_stubs "
                "app/proto/bastion.proto`"
            ),
        ) from e


class StartBody(BaseModel):
    host: str = "0.0.0.0"
    port: int = 50051


class PublishBody(BaseModel):
    tenant_id: str
    action: str
    metadata: dict = {}


@router.post("/start")
async def grpc_start(body: StartBody, _user: Any = Depends(_admin_only)) -> dict:
    global _grpc_task, _grpc_started_at, _grpc_port
    _check_grpc_available()
    if _grpc_task is not None and not _grpc_task.done():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="already_running"
        )
    from services.grpc_server import serve_grpc
    _grpc_port = body.port
    _grpc_started_at = datetime.now(UTC)
    _grpc_task = asyncio.create_task(serve_grpc(body.host, body.port))
    return {"running": True, "port": body.port, "started_at": _grpc_started_at.isoformat()}


@router.post("/stop")
async def grpc_stop(_user: Any = Depends(_admin_only)) -> dict:
    global _grpc_task, _grpc_started_at
    if _grpc_task is None:
        return {"running": False, "stopped": False}
    _grpc_task.cancel()
    try:
        await _grpc_task
    except (asyncio.CancelledError, Exception):
        logging.getLogger(__name__).debug("ignored error", exc_info=True)
    _grpc_task = None
    _grpc_started_at = None
    return {"running": False, "stopped": True}


@router.get("/status")
async def grpc_status(_user: Any = Depends(_admin_only)) -> dict:
    running = _grpc_task is not None and not _grpc_task.done()
    return {
        "running": running,
        "port": _grpc_port,
        "started_at": _grpc_started_at.isoformat() if _grpc_started_at else None,
    }


@router.post("/publish-test")
async def grpc_publish_test(body: PublishBody, _user: Any = Depends(_admin_only)) -> dict:
    try:
        from services.grpc_server import publish_event
    except ImportError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="grpc_module_unavailable"
        ) from e
    event = {
        "event_id": "test-" + datetime.now(UTC).isoformat(),
        "tenant_id": body.tenant_id,
        "action": body.action,
        "timestamp": int(datetime.now(UTC).timestamp()),
        "metadata": body.metadata,
    }
    await publish_event(body.tenant_id, event)
    return {"published": True, "event": event}
