"""Behavioral regression for included-router endpoint-limit discovery.

covers: BAS-028
"""
from fastapi import APIRouter, FastAPI

from utils import rate_limit_decorator as limits


# covers: BAS-028
def test_nested_and_repeated_router_limits_keep_effective_paths(monkeypatch):
    registrations = []
    monkeypatch.setattr(limits, "register_endpoint_limit", lambda *args: registrations.append(args))
    inner = APIRouter(prefix="/commands")

    @inner.post("/execute")
    @limits.rate_limit(requests=120, window=60, methods=["POST"])
    async def execute():
        # covers: BAS-028
        return {"ok": True}

    outer = APIRouter(prefix="/v1")
    outer.include_router(inner)
    app = FastAPI()
    app.include_router(outer, prefix="/api")
    app.include_router(outer, prefix="/alternate")

    limits.register_decorated_routes(app)

    assert registrations == [
        ("POST", "/api/v1/commands/execute", 120, 60),
        ("POST", "/alternate/v1/commands/execute", 120, 60),
    ]


# covers: BAS-028
def test_only_decorated_http_endpoints_register_limits(monkeypatch):
    registrations = []
    monkeypatch.setattr(limits, "register_endpoint_limit", lambda *args: registrations.append(args))
    router = APIRouter()

    @router.get("/limited")
    @limits.rate_limit(requests=7, window=11, methods=["GET"])
    async def limited():
        # covers: BAS-028
        return {"ok": True}

    @router.get("/ordinary")
    async def ordinary():
        # covers: BAS-028
        return {"ok": True}

    app = FastAPI()
    app.include_router(router, prefix="/api")
    limits.register_decorated_routes(app)

    assert registrations == [("GET", "/api/limited", 7, 11)]
