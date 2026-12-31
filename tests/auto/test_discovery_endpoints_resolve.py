"""Every URL the discovery documents advertise must be a real route.

api.zoneity.com once advertised ten URLs that returned 404 (an /api/v1 prefix
that does not exist, a wrong PAR path) and a registration endpoint that is
superadmin-only. Clients that follow discovery broke on them.
"""
from urllib.parse import urlparse

from httpx import ASGITransport, AsyncClient
from starlette.routing import Match

DOCS = ("/.well-known/openid-configuration", "/.well-known/oauth-authorization-server")


def _resolves(app, path: str) -> bool:
    scope = {"type": "http", "path": path, "method": "GET", "root_path": ""}
    for route in app.routes:
        match, _ = route.matches(scope)
        if match in (Match.FULL, Match.PARTIAL):
            return True
    return False


async def _get(app, path):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(path)
    assert r.status_code == 200, path
    return r.json()


async def test_discovery_lists_no_registration_endpoint():
    from main import app
    for path in DOCS:
        assert "registration_endpoint" not in await _get(app, path), path


async def test_both_documents_agree():
    from main import app
    assert await _get(app, DOCS[0]) == await _get(app, DOCS[1])


async def test_every_advertised_url_is_a_route():
    from main import app
    doc = await _get(app, DOCS[0])
    issuer = doc["issuer"]
    urls = {k: v for k, v in doc.items() if isinstance(v, str) and v.startswith(("http://", "https://"))}
    assert len(urls) >= 7
    broken = []
    for key, url in urls.items():
        if key == "issuer":
            continue
        assert url.startswith(issuer + "/"), key
        if not _resolves(app, urlparse(url).path):
            broken.append(f"{key}: {url}")
    assert not broken, broken


def test_the_check_catches_a_missing_route():
    from main import app
    assert not _resolves(app, "/api/par/create")
    assert not _resolves(app, "/api/v1/oidc/token")
    assert _resolves(app, "/api/oauth/par")
