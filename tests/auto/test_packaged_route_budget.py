"""Packaged limiter contract, run under FastAPI 0.136.3 and 0.137.0.

Use real included routers: direct app routes alone miss the 0.137 regression.
"""

from types import SimpleNamespace

import pytest
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient

from app.middleware import rate_limiter as limiter
from services import access_control


pytestmark = pytest.mark.asyncio


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(limiter, "_counter", limiter.SlidingWindowCounter())
    monkeypatch.setattr(limiter, "_endpoint_limits", {})
    monkeypatch.setattr(limiter, "_last_cleanup", 1000.0)
    monkeypatch.setattr(limiter, "time", SimpleNamespace(time=lambda: 1000.0))
    monkeypatch.setattr(access_control, "RATE_LIMIT_TIERS", {"anonymous": (10, 3600)})
    app = FastAPI()
    app.add_middleware(limiter.RateLimitMiddleware)
    return app


def assert_limited(response, limit, window):
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"
    assert response.headers["Retry-After"] == str(window)
    assert response.headers["X-RateLimit-Limit"] == str(limit)
    assert response.headers["X-RateLimit-Remaining"] == "0"
    assert response.headers["X-RateLimit-Reset"] == str(1000 + window)


async def test_concrete_download_paths_share_template_budget_before_dependencies(app):
    executed = []
    dependencies = []
    router = APIRouter(prefix="/products")

    async def authorize():
        dependencies.append(True)

    @router.get("/{product_id}/download/{version}", dependencies=[Depends(authorize)])
    async def download(product_id: str, version: str):
        executed.append((product_id, version))
        return {"ok": True}

    app.include_router(router, prefix="/api")
    template = "/api/products/{product_id}/download/{version}"
    limiter.register_endpoint_limit("GET", template, 1, 60)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        first = await client.get("/api/products/alpha/download/1?source=one")
        second = await client.get("/api/products/beta/download/2?source=two")

    assert first.status_code == 200
    assert first.headers["X-RateLimit-Limit"] == "10"
    assert first.headers["X-RateLimit-Remaining"] == "9"
    assert_limited(second, 1, 60)
    assert executed == [("alpha", "1")]
    assert dependencies == [True]
    keys = list(limiter._counter._windows)
    assert len(keys) == 2  # One template budget and one global IP budget.
    assert [key for key in keys if key.startswith("ep:")][0].endswith(f":GET:{template}")
    assert all("alpha" not in key and "beta" not in key for key in keys)
    # Endpoint denial still precedes (and does not charge) the global tier.
    assert len(next(value for key, value in limiter._counter._windows.items() if key.startswith("ip:"))) == 1


@pytest.mark.parametrize("included", [False, True])
async def test_static_route_keeps_its_method_budget_and_429_headers(app, included):
    executed = []
    router = APIRouter()

    @router.post("/export")
    async def export():
        executed.append(True)
        return {"ok": True}

    if included:
        app.include_router(router, prefix="/api")
    else:
        app.add_api_route("/api/export", export, methods=["POST"])
    limiter.register_endpoint_limit("POST", "/api/export", 1, 60)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.post("/api/export")).status_code == 200
        assert_limited(await client.post("/api/export"), 1, 60)
    assert executed == [True]


async def test_nested_repeated_includes_keep_effective_template_budgets(app):
    dependencies = []
    executed = []
    inner = APIRouter(prefix="/products")

    async def authorize():
        dependencies.append(True)

    @inner.get("/{product}/download/{version}", dependencies=[Depends(authorize)])
    async def download(product: str, version: str):
        executed.append((product, version))
        return {"ok": True}

    outer = APIRouter(prefix="/v1")
    outer.include_router(inner)
    app.include_router(outer, prefix="/api/primary")
    app.include_router(outer, prefix="/api/alternate")
    for prefix in ("primary", "alternate"):
        limiter.register_endpoint_limit(
            "GET", f"/api/{prefix}/v1/products/{{product}}/download/{{version}}", 1, 60,
        )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for prefix in ("primary", "alternate"):
            assert (await client.get(f"/api/{prefix}/v1/products/alpha/download/1")).status_code == 200
            assert_limited(await client.get(f"/api/{prefix}/v1/products/beta/download/2"), 1, 60)

    assert dependencies == [True, True]
    assert executed == [("alpha", "1"), ("alpha", "1")]
    keys = set(limiter._counter._windows)
    assert keys == {
        "ip:127.0.0.1",
        "ep:127.0.0.1:GET:/api/primary/v1/products/{product}/download/{version}",
        "ep:127.0.0.1:GET:/api/alternate/v1/products/{product}/download/{version}",
    }
    assert len(limiter._counter._windows["ip:127.0.0.1"]) == 2


async def test_shared_router_does_not_apply_limits_to_another_app(app):
    router = APIRouter()

    @router.get("/download/{file_id}")
    async def download(file_id: str):
        return {"ok": True}

    app.include_router(router, prefix="/api")
    other_app = FastAPI()
    other_app.include_router(router, prefix="/api")
    limiter.register_endpoint_limit("GET", "/api/download/{file_id}", 1, 60)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/api/download/one")).status_code == 200
        assert_limited(await client.get("/api/download/two"), 1, 60)
    async with AsyncClient(transport=ASGITransport(app=other_app), base_url="http://test") as client:
        response = await client.get("/api/download/three")
    assert response.status_code == 200
    assert "X-RateLimit-Limit" not in response.headers
    assert len(limiter._counter._windows["ip:127.0.0.1"]) == 1


async def test_router_included_after_first_request_is_gated(app):
    executed = []
    router = APIRouter()

    @router.get("/download/{file_id}")
    async def download(file_id: str):
        executed.append(file_id)
        return {"ok": True}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/health")).status_code == 404
        app.include_router(router, prefix="/api")
        limiter.register_endpoint_limit("GET", "/api/download/{file_id}", 1, 60)
        assert (await client.get("/api/download/one")).status_code == 200
        assert_limited(await client.get("/api/download/two"), 1, 60)
    assert executed == ["one"]


@pytest.mark.parametrize(
    "kind, expected_status",
    [("missing", 404), ("method", 405), ("redirect", 307), ("ordinary", 200)],
)
async def test_nonmatching_paths_still_share_global_tier(app, monkeypatch, kind, expected_status):
    monkeypatch.setattr(access_control, "RATE_LIMIT_TIERS", {"anonymous": (2, 3600)})
    router = APIRouter()

    @router.get("/download/{file_id}")
    async def download(file_id: str):
        pytest.fail("A nonmatching request must not execute the download handler")

    @router.get("/ordinary/{file_id}")
    async def ordinary(file_id: str):
        return {"ok": True}

    app.include_router(router, prefix="/api")
    limiter.register_endpoint_limit("GET", "/api/download/{file_id}", 1, 60)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", follow_redirects=False) as client:
        async def request(file_id):
            if kind == "missing":
                return await client.get(f"/api/download/{file_id}/missing")
            if kind == "method":
                return await client.post(f"/api/download/{file_id}")
            if kind == "ordinary":
                return await client.get(f"/api/ordinary/{file_id}")
            return await client.get(f"/api/download/{file_id}/")

        for file_id in ("one", "two"):
            response = await request(file_id)
            assert response.status_code == expected_status
            assert response.headers["X-RateLimit-Limit"] == "2"
        assert_limited(await request("three"), 2, 3600)

    assert len(limiter._counter._windows) == 1
    assert next(iter(limiter._counter._windows)).startswith("ip:")


@pytest.mark.parametrize("tier", ["free", "pro", "enterprise", "admin"])
async def test_endpoint_limits_still_apply_to_authenticated_tiers(app, monkeypatch, tier):
    dependencies = []
    executed = []
    router = APIRouter()
    monkeypatch.setattr(limiter, "_extract_user_id", lambda request: "owner")
    monkeypatch.setattr(limiter, "_get_cached_tier", lambda user_id, now: tier)
    maximum = 0 if tier in {"enterprise", "admin"} else 3
    monkeypatch.setattr(access_control, "RATE_LIMIT_TIERS", {tier: (maximum, 3600)})

    async def authorize():
        dependencies.append(True)

    @router.get("/download/{file_id}", dependencies=[Depends(authorize)])
    async def download(file_id: str):
        executed.append(file_id)
        return {"ok": True}

    app.include_router(router, prefix="/api")
    limiter.register_endpoint_limit("GET", "/api/download/{file_id}", 1, 60)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        first = await client.get("/api/download/one")
        second = await client.get("/api/download/two")
    assert first.status_code == 200
    assert first.headers["X-RateLimit-Tier"] == tier
    assert first.headers["X-RateLimit-Limit"] == (str(maximum) if maximum else "unlimited")
    assert first.headers["X-RateLimit-Remaining"] == (str(maximum - 1) if maximum else "unlimited")
    assert_limited(second, 1, 60)
    assert dependencies == [True]
    assert executed == ["one"]
    if maximum:
        assert len(limiter._counter._windows["tier:owner"]) == 1
    else:
        assert "tier:owner" not in limiter._counter._windows


async def test_authenticated_global_tier_denies_before_dependencies(app, monkeypatch):
    dependencies = []
    router = APIRouter()
    monkeypatch.setattr(limiter, "_extract_user_id", lambda request: "owner")
    monkeypatch.setattr(limiter, "_get_cached_tier", lambda user_id, now: "pro")
    monkeypatch.setattr(access_control, "RATE_LIMIT_TIERS", {"pro": (1, 3600)})

    async def authorize():
        dependencies.append(True)

    @router.get("/ordinary/{file_id}", dependencies=[Depends(authorize)])
    async def ordinary(file_id: str):
        return {"ok": True}

    app.include_router(router, prefix="/api")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/api/ordinary/one")).status_code == 200
        response = await client.get("/api/ordinary/two")
    assert_limited(response, 1, 3600)
    assert response.headers["X-RateLimit-Tier"] == "pro"
    assert dependencies == [True]
    assert set(limiter._counter._windows) == {"tier:owner"}


async def test_handler_http_error_keeps_global_headers(app):
    @app.get("/api/missing-object/{object_id}")
    async def missing_object(object_id: str):
        raise HTTPException(status_code=404)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/missing-object/one")
    assert response.status_code == 404
    assert response.headers["X-RateLimit-Limit"] == "10"
    assert response.headers["X-RateLimit-Remaining"] == "9"


async def test_existing_exemptions_are_preserved(app):
    @app.get("/health")
    @app.get("/login")
    async def page():
        return {"ok": True}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for path in ("/health", "/login"):
            response = await client.get(path)
            assert response.status_code == 200
            assert "X-RateLimit-Limit" not in response.headers
    assert not limiter._counter._windows
