"""Every route that answers without a login is declared, and the rest refuse anonymous callers.

Login is enforced per route (a require_user dependency), not by a path list
in a middleware, so a new route that forgets the dependency is silently public.
This test lists every route with no auth dependency and compares it with
public_routes.txt: adding a public route means adding it there, in review.
It also checks the superadmin MFA exemptions name real routes, and that
protected GET routes answer 401/403 to a caller with no credentials.
"""
from pathlib import Path

import main
from database import Base, get_db
from httpx import ASGITransport, AsyncClient
from middleware import auth as auth_mw
from middleware import rate_limiter
from services import security_audit
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

ALLOWLIST = Path(__file__).with_name("public_routes.txt")
# Dependencies that refuse a caller who is not signed in. get_current_user alone
# does not: it yields None, so a route with only that is public (and listed).
AUTH_DEPS = {"require_user", "require_scim_context", "require_security_audit_reader", "_admin_only"}
# Whole families whose members are public by design (one provider per route).
PUBLIC_PREFIXES = ("/api/auth/social/", "/.well-known/")


def _routes(app):
    for r in app.routes:
        if type(r).__name__ == "_IncludedRouter":
            ctx = r.effective_route_contexts
            yield from (ctx() if callable(ctx) else ctx)
        elif hasattr(r, "dependant"):
            yield r


def _dep_names(dep, acc):
    if dep is None:
        return acc
    if dep.call is not None:
        acc.add(getattr(dep.call, "__name__", ""))
    for d in dep.dependencies:
        _dep_names(d, acc)
    return acc


def _classify():
    public, protected = set(), []
    for r in _routes(main.app):
        names = _dep_names(r.dependant, set())
        for m in sorted(r.methods or ()):
            if m == "HEAD":
                continue
            if names & AUTH_DEPS:
                protected.append((m, r.path))
            elif not r.path.startswith(PUBLIC_PREFIXES):
                public.add(f"{m} {r.path}")
    return public, protected


def _allowlist():
    lines = ALLOWLIST.read_text(encoding="utf-8").splitlines()
    return {ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")}


def test_every_unauthenticated_route_is_declared():
    public, _ = _classify()
    declared = _allowlist()
    undeclared = sorted(public - declared)
    stale = sorted(declared - public)
    assert not undeclared, f"routes answer without login but are not in public_routes.txt: {undeclared}"
    assert not stale, f"public_routes.txt lists routes that are gone or now need login: {stale}"


def test_mfa_exemptions_name_real_routes():
    paths = {r.path for r in _routes(main.app)}
    for entry in auth_mw._MFA_GATE_EXEMPT:
        hit = any(p.startswith(entry) for p in paths) if entry.endswith("/") else entry in paths
        assert hit, f"_MFA_GATE_EXEMPT entry {entry!r} matches no route"


async def test_protected_get_routes_refuse_anonymous(monkeypatch):
    _, protected = _classify()
    paths = sorted({p for m, p in protected if m == "GET" and "{" not in p})
    assert len(paths) > 100, "route discovery found too few protected routes"
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(security_audit, "async_session", sessions)

    async def _db():
        async with sessions() as s:
            yield s

    main.app.dependency_overrides[get_db] = _db
    try:
        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://t") as c:
            answered = {}
            for p in paths:
                # Each probe starts with a fresh window: this checks login, not the rate limit.
                monkeypatch.setattr(rate_limiter, "_counter", rate_limiter.SlidingWindowCounter())
                answered[p] = (await c.get(p)).status_code
    finally:
        main.app.dependency_overrides.pop(get_db, None)
        await engine.dispose()
    leaks = {p: code for p, code in answered.items() if code not in (401, 403)}
    assert not leaks, f"protected routes answered an anonymous GET: {leaks}"
