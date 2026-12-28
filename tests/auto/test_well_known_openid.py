"""OpenID Connect discovery is served at the issuer root.

Discovery 1.0 section 4: a client takes the issuer and fetches
<issuer>/.well-known/openid-configuration. The issuer is the site root, so the
root path must answer with the same document as /api/oidc/.well-known/...
"""
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from routers.oidc import router as oidc_router
from routers.well_known import router as well_known_router


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(well_known_router, prefix="/.well-known")
    app.include_router(oidc_router, prefix="/api")
    return app


async def test_root_discovery_matches_the_oidc_one():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://t") as c:
        root = await c.get("/.well-known/openid-configuration")
        inner = await c.get("/api/oidc/.well-known/openid-configuration")
    assert root.status_code == 200
    assert root.json() == inner.json()
    doc = root.json()
    assert doc["authorization_endpoint"] == doc["issuer"] + "/api/oidc/authorize"
    assert "S256" in doc.get("code_challenge_methods_supported", [])
