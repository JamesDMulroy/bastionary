#!/usr/bin/env python3
"""
Bastionary Backend — FastAPI entry point

Self-hosted identity platform:
- Authentication (JWT, MFA, SSO)
- Licensing (validate, activate, revoke)
- Product delivery & updates
- Audit trail & compliance
"""

import hmac
import logging
import sys
# Recursion-limit bump removed (C10, finish/2026-06-02): the elevated 5000 limit
# was added when 380+/1100-include router chains risked exceeding the default
# depth on startup. The R1 prune cut ~320 canned stub routers (now 238 routers /
# 880 routes); `import main` + lifespan + request routing all verified working at
# the interpreter default (1000). Restored to default to avoid masking genuine
# unbounded recursion.
from sentry_init import init_sentry; init_sentry()
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# Import all routers (97 endpoints across auth, licensing, OIDC, SAML, SCIM, admin)
import commands.definitions  # noqa: F401 — eager load all 404 command handlers
import commands.sales  # noqa: F401 — optional licence sales + in-app feedback
import commands.trials  # noqa: F401 — trial licences (TRIAL.CREATE/STATUS/EXTEND)
import commands.offline  # noqa: F401 — offline licence files (LICENSE.*_OFFLINE)
import commands.payments  # noqa: F401 — seller payment providers (PAYMENT.*)
from routers import (
    auth, health, license, apps, permissions, teams,
    sessions, webauthn, mfa, admin, service, users, organizations,
    oidc, saml, scim, scim_groups, oidc_consent,
    access_control, abac, account_recovery, analytics,
    auth_hooks, config_mgmt, consent, cross_org,
    custom_claims, delegated_admin, device_auth, domain_verification,
    downloads, dpop, email, email_change, email_otp,
    compliance, enterprise_connections, enterprise_portal, entitlements, experiments, fga, fga_model, fga_review, authz_v1, authzen, flags,
    floating_license, gdpr, guest, guest_conversion, home_realm,
    impersonation, ldap, license_crypto_tools, license_file, login_history,
    m2m, magic_link, managed_login, mcp, messenger_ws, metrics, nested_orgs,
    password_check, password_expiry, policy, progressive_profile,
    push_notifications, retention, risk_auth, role_hierarchy,
    par, saml_catalog, saml_public, session_alerts, session_mgmt, sms_auth, sms_login,
    social_auth, social_unlink, sse, sso_enforcement, 
    tenant_isolation, trusted_devices,
    updates, user_bulk, user_metadata, webhook_replay,
    webhook_retention, webhook_test, webhooks, well_known, agent_auth,
    execute, admin_extended, contact,
    provision, resend_webhook,
    branding, captcha, breached_password, anomaly,
    audit,
    rate_limiter, encryption, jwt_keys, password_policy, bot_detection,
    account_lockout, impossible_travel, password_strength, token_rotation,
    webhook_idempotency,
    ab_testing, backup, data_retention, mau_tracking, username_cooldown,
    delta_updates, risk_engine, flow_engine, prometheus_metrics, structured_logging,
    adaptive_mfa, api_key_rotation, geographic_session, step_up_auth, read_replicas,
)
# Sprint follow-up #5
from routers import (
    audit_retention, config_audit, session_limits, session_analytics,
    mfa_enrollment_reminder,
)
# Sprint follow-up #6
from routers import (
    webauthn_challenges, webhook_dispatch, session_geographic,
    domain_auto_join, profile_pictures,
)
# Sprint follow-up #7
from routers import (
    dpop_tokens, email_templates, haveibeenpwned,
    org_activity, oidc_client_secrets,
)
# Sprint follow-up #8
from routers import (
    breached_password_db, license_machines, 
    flow_runner,
)
# Sprint follow-up #9 — wired
from routers import (
    discoverable_credentials, license_transfer, 
    impersonation_guard, url_org_sync,
)
# Sprint follow-up #10
from routers import (
    feature_flags, policy_engine, session_manager,
    infra_manager, offline_license,
)
# Sprint follow-up #11
from routers import (
    db_admin, oidc_provider, email_sender,
    product_stats, sms_mfa,
)
# Sprint follow-up #12
from routers import (
    m2m_service, par_service, 
    organization_sso,
)
# Sprint follow-up #13
from routers import (
    mfa_service, webauthn_service, webhook_service,
    saml_service, session_service,
)
# Sprint follow-up #14
from routers import (
    email_service, mcp_auth, service_manager,
    config_manager, cross_org_collab,
)
# Sprint follow-up #15
from routers import (
    fga_service, ldap_auth, license_crypto,
    user_import_export, team,
)
# Sprint follow-up #16
from routers import (
    anomaly_detection, guest_auth, organization,
    permission, product,
)
# Sprint follow-up #17
from routers import (
    saml_auth, user,
    compliance_service, consent_service,
)
# Sprint follow-up #18
from routers import (
    account_recovery_api, branding_api, captcha_api,
    gdpr_api,
)
# Sprint follow-up #19
from routers import (
    home_realm_service, push_notifications_service, data_retention_service,
    audit_retention_service, geographic_session_service,
)
# Sprint follow-up #20
from routers import (
    app_service, task12_patch_service, email_providers_service,
    sms_providers_service,
)
# Wave 5-18 real introspecting probes (the canned 0.5.0-sprint stubs were
# removed as surface-inflation cruft, R1 finish/2026-06-02). These 5 were
# upgraded to genuine 0.5.1 status probes and are retained.
from routers import (
    cluster_health, kerberos_proxy, mtls_bridge, kafka_acl, oauth_pkce,
)
# Sprint follow-up: 5 PLANNED -> BUILT (presence/cookie consent/entities/vpn detection)
from routers import (
    presence, cookie_consent, entities, vpn_detection,
)
# Sprint follow-up: 5 PLANNED -> BUILT (webhooks-outbound/tenant-lifecycle/custom-domain/tenant-rate-limit/backup-scheduler)
from routers import (
    webhooks_outbound, tenant_lifecycle, custom_domain,
    tenant_rate_limit, backup_scheduler as backup_scheduler_router,
)
# Bastionary closure: wire previously-orphan security_tools router
from routers import security_tools as security_tools_router

# Middleware imports
from middleware.admin_mfa import AdminMfaMiddleware as _AdminMfaMiddleware
from middleware.security_audit import SecurityAuditMiddleware as _SecurityAuditMiddleware
try:
    from middleware.security_headers import SecurityHeadersMiddleware as _SecurityHeadersMiddleware
except ImportError:
    _SecurityHeadersMiddleware = None
try:
    from middleware.rate_limiter import RateLimitMiddleware as _RateLimitMiddleware
except ImportError:
    _RateLimitMiddleware = None
try:
    from middleware.body_size_limit import BodySizeLimitMiddleware as _BodySizeLimitMiddleware
except ImportError:
    _BodySizeLimitMiddleware = None

# Database
from database import init_db

# Config
from config import get_settings
settings = get_settings()

# Logging setup -- structured JSON output for log aggregation
try:
    from pythonjsonlogger import jsonlogger as _jsonlogger
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(_jsonlogger.JsonFormatter('%(asctime)s %(name)s %(levelname)s %(message)s'))
    logging.root.setLevel(logging.INFO)
    logging.root.addHandler(_handler)
except Exception:
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
from utils.access_logging import configure_access_logging
configure_access_logging()  # covers: BAS-034
logger = logging.getLogger(__name__)

# Lifespan hook for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Bastionary backend...")
    await init_db()
    logger.info("Database initialized")

    # A fresh install sets itself up: default roles, permissions and the first
    # administrator (password from BASTION_SUPERADMIN_PASSWORD).
    from seed import first_run_setup
    await first_run_setup()

    # Load persisted runtime config overrides (e.g. default provider selections)
    # into this worker's in-process cache so provider routers resolve the
    # operator-chosen defaults instead of falling back to env-only defaults.
    from database import async_session
    import services.runtime_config as runtime_config
    async with async_session() as db:
        await runtime_config.warm_cache(db)
    logger.info("Runtime config cache warmed")

    # Register per-endpoint rate limits declared via the @rate_limit decorator.
    # Routers are included at import time, so app.routes is fully populated here.
    # Without this, decorated limits (e.g. /api/v1/execute 120/min) are dead.
    from utils.rate_limit_decorator import register_decorated_routes
    register_decorated_routes(app)
    logger.info("Per-endpoint rate limits registered")

    # covers: BAS-035
    import asyncio
    from contextlib import suppress
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy.pool import NullPool
    from services.mail_dispatcher import consume_mail
    mail_task = None
    mail_engine = None
    if "postgresql" in settings.database_url:
        # Separate connections prevent request-pool starvation while a user lock is held.
        mail_engine = create_async_engine(settings.database_url, poolclass=NullPool)
        mail_sessions = async_sessionmaker(mail_engine, expire_on_commit=False)
        mail_task = asyncio.create_task(consume_mail(mail_sessions), name="mail-delivery")
    try:
        yield
    finally:
        if mail_task is not None:
            mail_task.cancel()
            try:
                with suppress(asyncio.CancelledError):
                    await mail_task
            finally:
                await mail_engine.dispose()

    # Shutdown
    logger.info("Shutting down Bastionary backend")

# Create FastAPI app
# S9: Swagger UI + OpenAPI schema are only served in debug mode. In production
# (BASTION_DEBUG unset/false) docs_url/openapi_url are None, so /api/docs,
# /api/redoc, and /api/openapi.json all 404 — no API surface disclosure.
_docs_enabled = settings.debug
app = FastAPI(
    title="Bastionary",
    description="Bastionary — self-hosted identity platform: authentication, SSO/SCIM, licensing, and update delivery.",
    version="1.0.0",
    docs_url="/api/docs" if _docs_enabled else None,
    redoc_url="/api/redoc" if _docs_enabled else None,
    openapi_url="/api/openapi.json" if _docs_enabled else None,
    lifespan=lifespan
)

# ── Hosted admin UI pages ──────────────────────────────────────────────────
from pathlib import Path as _Path
from fastapi.responses import HTMLResponse, FileResponse
import hosted_csp as _hosted_csp
_HOSTED_DIR = _Path(__file__).parent / "hosted"
_STATIC_DIR = _Path(__file__).parent / "static"
_STATIC_DIR.mkdir(exist_ok=True)
class _RevalidatedStatic(StaticFiles):
    """Page scripts change with their HTML: browsers revalidate (ETag) instead of guessing."""
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers.setdefault("Cache-Control", "no-cache")
        return response


app.mount("/static", _RevalidatedStatic(directory=str(_STATIC_DIR)), name="static")

# Route → HTML file mapping. Add new pages here — no boilerplate function needed.
_UI_PAGES: list[tuple[str, str]] = [
    # Auth & account
    ("/login",               "login.html"),
    ("/signup",              "login.html"),
    ("/forgot-password",     "forgot-password.html"),
    ("/reset-password",      "reset-password.html"),
    ("/verify-email",        "verify-email.html"),
    ("/account",             "account.html"),
    ("/onboarding",          "onboarding.html"),
    ("/device",              "device.html"),
    # Core admin
    ("/",                    "landing.html"),
    ("/admin",               "admin.html"),
    ("/users-ui",            "users.html"),
    ("/teams",               "teams.html"),
    ("/audit",               "audit.html"),
    # Commerce
    ("/products",            "products.html"),
    # Security & auth methods
    ("/security",            "security.html"),
    ("/sessions",            "sessions.html"),
    ("/auth-methods",        "auth-methods.html"),
    ("/tokens",              "tokens.html"),
    ("/dpop",                "dpop.html"),
    ("/m2m",                 "m2m.html"),
    ("/threat",              "threat.html"),
    ("/risk",                "risk.html"),
    ("/api-keys",            "api-keys.html"),
    # Developer / delivery
    ("/apps",                "apps.html"),
    ("/mcp-clients",         "mcp-clients.html"),
    ("/agents",              "agents.html"),
    ("/flags",               "flags.html"),
    ("/entitlements",        "entitlements.html"),
    ("/consent",             "consent.html"),
    ("/flows",               "flows.html"),
    ("/channels",            "channels.html"),
    ("/webhooks",            "webhooks.html"),
    ("/updates",             "updates.html"),
    ("/installs",            "installs.html"),
    ("/developers",          "developers.html"),
    ("/docs-site",           "developers.html"),
    # Enterprise
    ("/licenses",            "licenses.html"),
    ("/trials",              "trials.html"),
    ("/offline",             "offline.html"),
    ("/saml",                "saml.html"),
    ("/sso-enforcement",     "sso-enforcement.html"),
    ("/enterprise-connections", "enterprise-connections.html"),
    ("/enterprise",          "enterprise.html"),
    ("/roles",               "roles.html"),
    ("/fga",                 "fga.html"),
    ("/jit",                 "jit.html"),
    ("/domains",             "domains.html"),
    ("/gdpr",                "gdpr.html"),
    ("/policy",              "policy.html"),
    ("/certs",               "certs.html"),
    ("/keys",                "keys.html"),
    ("/network",             "network.html"),
    ("/services",            "services.html"),
    ("/downloads",           "downloads.html"),
    ("/system",              "system.html"),
    # Auth hooks / SOC 2
    ("/hooks",               "hooks.html"),
    # Misc
    ("/status",              "status.html"),
]

# Pages that consume a one-time token (from the URL fragment) must never be cached.
_NO_STORE_PAGES = {"/reset-password", "/verify-email", "/device"}

def _make_html_handler(filepath: _Path, no_store: bool = False):
    """Return a FastAPI route handler that serves a single HTML file."""
    # no-referrer: belt and braces for the legacy ?token= links, so the token can't
    # leak to any origin (fonts, links) via Referer.
    headers = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"} if no_store else {}
    if _hosted_csp.is_inline_free(filepath):
        headers["Content-Security-Policy"] = _hosted_csp.STRICT_CSP
    async def handler() -> FileResponse:
        return FileResponse(filepath, headers=headers)
    return handler

for _route, _filename in _UI_PAGES:
    app.add_api_route(
        _route,
        _make_html_handler(_HOSTED_DIR / _filename, _route in _NO_STORE_PAGES),
        methods=["GET"],
        response_class=HTMLResponse,
        tags=["hosted-ui"],
        include_in_schema=False,
    )


# ── Request counters + latency histogram (in-process, exposed via /metrics) ─
_COUNTERS = {"total": 0, "4xx": 0, "5xx": 0}
# Prometheus-style cumulative histogram buckets (seconds)
_LATENCY_BUCKETS_S = (0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
_LATENCY_HIST = {b: 0 for b in _LATENCY_BUCKETS_S}
_LATENCY_HIST_INF = 0
_LATENCY_SUM_S = 0.0

@app.middleware("http")
async def _count_requests(request: Request, call_next):
    import time as _t
    t0 = _t.perf_counter()
    resp = await call_next(request)
    dt = _t.perf_counter() - t0
    _COUNTERS["total"] += 1
    s = resp.status_code
    if 400 <= s < 500:
        _COUNTERS["4xx"] += 1
    elif s >= 500:
        _COUNTERS["5xx"] += 1
    global _LATENCY_HIST_INF, _LATENCY_SUM_S
    _LATENCY_SUM_S += dt
    _LATENCY_HIST_INF += 1
    for b in _LATENCY_BUCKETS_S:
        if dt <= b:
            _LATENCY_HIST[b] += 1
    return resp


# SOC 2 CC6: Admin MFA enforcement (enabled when BASTION_ADMIN_REQUIRE_MFA=true)
app.add_middleware(_AdminMfaMiddleware)

# Rate limiting (per-IP sliding window, brute-force protection on auth endpoints).
# Added BEFORE security headers so that SecurityHeadersMiddleware ends up OUTERMOST
# (Starlette wraps last-added first): rate-limit 429 short-circuits still pass back
# out through the security-headers layer and carry CSP/HSTS/X-Frame/nosniff.
if _RateLimitMiddleware is not None:
    app.add_middleware(_RateLimitMiddleware)

# Request body-size cap (NXT-38, defense-in-depth): reject oversized payloads with 413
# before they reach handler validation. Added before security headers so the 413 still
# passes back out through SecurityHeadersMiddleware (which stays outermost).
if _BodySizeLimitMiddleware is not None:
    app.add_middleware(_BodySizeLimitMiddleware)

# Capture denials inside the outer security-header layer.
app.add_middleware(_SecurityAuditMiddleware)  # covers: BAS-033

# CORS wraps every denial-producing middleware so browsers can read 429/413/503.
# Security headers stay outermost; the origin allowlist is unchanged.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "X-Page-Count", "X-Security-Request-ID", "Retry-After"]
)

# Security headers (HSTS, CSP, X-Frame-Options, X-Content-Type-Options, etc.) — outermost.
if _SecurityHeadersMiddleware is not None:
    app.add_middleware(_SecurityHeadersMiddleware)

# The legacy inline bot-detection shim was dead code after the real middleware
# migrated out of main.py. The dedicated middleware/service owns detection
# logic now. The previous no-op `async def bot_detection` shadowed the
# `routers.bot_detection` module imported at the top of this file (since both
# bound the same name `bot_detection`), which broke `_ALL_API_ROUTERS` registration.

# Router registry.
#
# Every router carries its own internal APIRouter(prefix="/<name>"). We mount
# them all at "/api" so the effective URL is exactly "/api<inner>/...". Prior
# versions set prefix="/api/<name>" on include_router which concatenated with
# the inner prefix and produced "/api/users/users/me" style URLs that broke
# every SDK caller. The unique exceptions:
#   - execute: no inner prefix; versioned under /api/v1/
#   - well_known: no inner prefix; served at /.well-known/*
#
# Versioned + well-known (special bases)
app.include_router(execute.router, prefix="/api/v1", tags=["execute"])
app.include_router(well_known.router, prefix="/.well-known", tags=["metadata"])
app.include_router(managed_login.router)

# Everything else mounts at /api and relies on each router's own inner prefix.
_ALL_API_ROUTERS = (
    # Core authentication
    # session_mgmt precedes sessions: both mount at prefix "/sessions"; its
    # literal /sessions/trusted-devices route must register before
    # sessions.py's /sessions/{session_id} param route or it gets shadowed.
    health, auth, users, session_mgmt, sessions, login_history,
    # MFA & Security
    mfa, webauthn, trusted_devices,
    # Authorization & Access Control
    permissions, access_control, abac, role_hierarchy, policy,
    # Teams & Organizations
    teams, organizations, nested_orgs,
    # SSO & Federation
    oidc, saml, saml_catalog, saml_public, enterprise_connections, social_auth,
    # Licensing
    license, floating_license, 
    # Entitlements
    entitlements, 
    # Products & Downloads
    apps, downloads, updates, 
    # Admin & Analytics
    admin, admin_extended, analytics, metrics, experiments, enterprise_portal,
    # Webhooks & Events
    webhooks, webhook_replay, webhook_test, resend_webhook,
    # SCIM & Directory
    scim, scim_groups, user_bulk,
    # Advanced Features
    agent_auth, dpop, mcp, par, m2m,
    # Account Management
    account_recovery, email, email_change, email_otp, magic_link, password_expiry,
    user_metadata,
    # Risk & Anomaly Detection
    risk_auth, anomaly, breached_password,
    # Tenant UX
    branding, captcha,
    # Audit
    audit,
    # Compliance & Retention
    compliance, gdpr, consent, retention,
    # Website-facing
    contact,
    # Cloud customer provisioning
    provision,
    # Previously-orphan routers (no explicit mount before)
    auth_hooks, config_mgmt, cross_org, custom_claims, delegated_admin,
    device_auth, domain_verification, fga, fga_model, fga_review, authz_v1, authzen, flags, guest,
    guest_conversion, home_realm, impersonation, ldap, license_crypto_tools,
    license_file, messenger_ws, oidc_consent, password_check,
    progressive_profile, push_notifications, service, session_alerts,
    sms_auth, sms_login, social_unlink, sse, sso_enforcement,
    tenant_isolation, webhook_retention,
    # Sprint follow-up: thin status routers for previously router-less services
    rate_limiter, encryption, jwt_keys, password_policy, bot_detection,
    account_lockout, impossible_travel, password_strength, token_rotation,
    webhook_idempotency,
    # Sprint follow-up #2: 5 more thin status routers
    ab_testing, backup, data_retention, mau_tracking, username_cooldown,
    # Sprint follow-up #3: 5 more thin status routers
    delta_updates, risk_engine, flow_engine, prometheus_metrics, structured_logging,
    # Sprint follow-up #4: 5 more thin status routers
    adaptive_mfa, api_key_rotation, geographic_session, step_up_auth, read_replicas,
    # Sprint follow-up #5: 5 more thin status routers
    audit_retention, config_audit, session_limits, session_analytics,
    mfa_enrollment_reminder,
    # Sprint follow-up #6: 5 more thin status routers
    webauthn_challenges, webhook_dispatch, session_geographic,
    domain_auto_join, profile_pictures,
    # Sprint follow-up #7: 5 more thin status routers
    dpop_tokens, email_templates, haveibeenpwned,
    org_activity, oidc_client_secrets,
    # Sprint follow-up #8: 5 more thin status routers
    breached_password_db, license_machines, 
    flow_runner,
    # Sprint follow-up #9 — wired
    discoverable_credentials, license_transfer, 
    impersonation_guard, url_org_sync,
    # Sprint follow-up #10: 5 more thin status routers
    feature_flags, policy_engine, session_manager,
    infra_manager, offline_license,
    # Sprint follow-up #11: 5 more thin status routers
    db_admin, oidc_provider, email_sender,
    product_stats, sms_mfa,
    # Sprint follow-up #12: 5 more thin status routers
    m2m_service, par_service, 
    organization_sso,
    # Sprint follow-up #13: 5 more thin status routers
    mfa_service, webauthn_service, webhook_service,
    saml_service, session_service,
    # Sprint follow-up #14: 5 more thin status routers
    email_service, mcp_auth, service_manager,
    config_manager, cross_org_collab,
    # Sprint follow-up #15: 5 more thin status routers
    fga_service, ldap_auth, license_crypto,
    user_import_export, team,
    # Sprint follow-up #16: 5 more thin status routers
    anomaly_detection, guest_auth, organization,
    permission, product,
    # Sprint follow-up #17: 5 more thin status routers
    saml_auth, user,
    compliance_service, consent_service,
    # Sprint follow-up #18: 5 more thin status routers
    account_recovery_api, branding_api, captcha_api,
    gdpr_api,
    # Sprint follow-up #19: 5 more thin status routers
    home_realm_service, push_notifications_service, data_retention_service,
    audit_retention_service, geographic_session_service,
    # Sprint follow-up #20: 5 more thin status routers
    app_service, task12_patch_service, email_providers_service,
    sms_providers_service,
    # Wave 5-18 real probes retained (canned 0.5.0-sprint stubs removed, R1)
    cluster_health, kerberos_proxy, mtls_bridge, kafka_acl, oauth_pkce,
    # Sprint follow-up: 5 PLANNED -> BUILT (presence/cookie consent/entities/vpn detection)
    presence, cookie_consent, entities, vpn_detection,
    # Sprint follow-up: 5 PLANNED -> BUILT (webhooks-outbound/tenant-lifecycle/custom-domain/tenant-rate-limit/backup-scheduler)
    webhooks_outbound, tenant_lifecycle, custom_domain,
    tenant_rate_limit, backup_scheduler_router,
    # Bastionary closure: previously-orphan security_tools
    security_tools_router,
)
for _r in _ALL_API_ROUTERS:
    app.include_router(_r.router, prefix="/api")

# Optional licence sales (docs/LICENCE-SALES.md): both answer 404 unless enabled.
from sales.routes import page_router as _sales_pages, webhook_router as _sales_webhook
app.include_router(_sales_webhook, prefix="/api")
app.include_router(_sales_pages)

# Seller payment providers (docs/PAYMENTS.md): 404 for any provider not configured.
from payments.routes import router as _payments_webhook
app.include_router(_payments_webhook, prefix="/api")

# ─────────────────────────────────────────────────────────────────────────
# Keep <-> Bastionary integration (v0.5.1)
# Concrete-bodied endpoints + WS that the Keep app subscribes to.
# Mounted directly at /api/<rebac|license|audit|sessions> so the
# external contract URLs match the documented Keep dependency spec.
# ─────────────────────────────────────────────────────────────────────────
from routers import keep_integration as _keep
app.include_router(_keep.rebac_router, prefix="/api")
app.include_router(_keep.license_router, prefix="/api")
app.include_router(_keep.audit_router, prefix="/api")
app.include_router(_keep.sessions_ws_router, prefix="/api")

# GraphQL + gRPC control-plane routers (added 2026-05-06)
try:
    from routers import graphql as _graphql_router  # type: ignore
    app.include_router(_graphql_router.router, tags=["graphql"])
except Exception as _e:  # noqa: BLE001
    import logging as _l
    _l.getLogger(__name__).warning("graphql router not mounted: %s", _e)
try:
    from routers import grpc_admin as _grpc_admin  # type: ignore
    app.include_router(_grpc_admin.router, tags=["grpc"])
except Exception as _e:  # noqa: BLE001
    import logging as _l
    _l.getLogger(__name__).warning("grpc_admin router not mounted: %s", _e)

# Well-known crawler files
@app.get("/robots.txt", include_in_schema=False)
async def robots_txt():
    return FileResponse(_STATIC_DIR / "robots.txt", media_type="text/plain")


# Health check
@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok", "service": "bastionary"}


import time as _time
_BOOT_TS = _time.time()

_DB_METRIC_CACHE: dict = {"ts": 0.0, "users": 0, "active_sessions": 0}
_DB_METRIC_TTL_S = 5.0

async def _refresh_db_metrics():
    """Refresh cached DB metrics at most once per TTL window."""
    now = _time.time()
    if now - _DB_METRIC_CACHE["ts"] < _DB_METRIC_TTL_S:
        return
    try:
        from database import async_session
        from sqlalchemy import text
        async with async_session() as db:
            r = await db.execute(text("SELECT COUNT(*) FROM users"))
            _DB_METRIC_CACHE["users"] = int(r.scalar() or 0)
            r = await db.execute(text(
                "SELECT COUNT(*) FROM sessions WHERE revoked = false AND expires_at > NOW()"
            ))
            _DB_METRIC_CACHE["active_sessions"] = int(r.scalar() or 0)
        _DB_METRIC_CACHE["ts"] = now
    except Exception:
        # Don't let metrics collection crash the endpoint
        _DB_METRIC_CACHE["ts"] = now


def _collect_metrics() -> dict:
    from commands.registry import registry
    try:
        from routers.execute import COMMAND_COUNTERS
    except Exception:
        COMMAND_COUNTERS = {}
    try:
        from routers.auth import LOGIN_COUNTERS
    except Exception:
        LOGIN_COUNTERS = {"ok": 0, "fail": 0, "mfa_challenge": 0, "blocked": 0}
    try:
        from services.sms.router import list_providers as _sp
        sms_n = len(_sp())
    except Exception:
        sms_n = 0
    try:
        from services.email.router import list_providers as _ep
        em_n = len(_ep())
    except Exception:
        em_n = 0
    cmd_ok = sum(c.get("ok", 0) for c in COMMAND_COUNTERS.values())
    cmd_err = sum(c.get("err", 0) for c in COMMAND_COUNTERS.values())
    # top 10 by total call count
    top = sorted(
        COMMAND_COUNTERS.items(),
        key=lambda kv: kv[1].get("ok", 0) + kv[1].get("err", 0),
        reverse=True,
    )[:10]
    return {
        "uptime_seconds": round(_time.time() - _BOOT_TS, 1),
        "commands_registered": registry.count,
        "providers_sms": sms_n,
        "providers_email": em_n,
        "requests_total": _COUNTERS["total"],
        "requests_4xx": _COUNTERS["4xx"],
        "requests_5xx": _COUNTERS["5xx"],
        "commands_executed_ok": cmd_ok,
        "commands_executed_err": cmd_err,
        "top_commands": [
            {"command": k, "ok": v.get("ok", 0), "err": v.get("err", 0)}
            for k, v in top
        ],
        "latency_buckets_s": dict(_LATENCY_HIST),
        "latency_count": _LATENCY_HIST_INF,
        "latency_sum_s": round(_LATENCY_SUM_S, 6),
        "users_total": _DB_METRIC_CACHE["users"],
        "active_sessions": _DB_METRIC_CACHE["active_sessions"],
        "logins_ok": LOGIN_COUNTERS.get("ok", 0),
        "logins_fail": LOGIN_COUNTERS.get("fail", 0),
        "logins_mfa_challenge": LOGIN_COUNTERS.get("mfa_challenge", 0),
        "logins_blocked": LOGIN_COUNTERS.get("blocked", 0),
    }


@app.get("/metrics", tags=["health"])
async def metrics(request: Request):
    token = settings.metrics_token
    if not token:
        return JSONResponse(status_code=403, content={"error": "FORBIDDEN", "detail": "metrics disabled: BASTION_METRICS_TOKEN not set"})
    provided = request.headers.get("x-metrics-token") or request.query_params.get("metrics_token", "")
    if not hmac.compare_digest(provided, token):
        return JSONResponse(status_code=403, content={"error": "FORBIDDEN"})
    await _refresh_db_metrics()
    m = _collect_metrics()
    accept = request.headers.get("accept", "")
    if "text/plain" in accept or request.query_params.get("format") == "prom":
        from fastapi.responses import PlainTextResponse
        lines = [
            "# HELP bastionary_uptime_seconds Process uptime in seconds",
            "# TYPE bastionary_uptime_seconds gauge",
            f"bastionary_uptime_seconds {m['uptime_seconds']}",
            "# HELP bastionary_commands_registered Number of registered command handlers",
            "# TYPE bastionary_commands_registered gauge",
            f"bastionary_commands_registered {m['commands_registered']}",
            "# HELP bastionary_providers Number of registered providers by kind",
            "# TYPE bastionary_providers gauge",
            f'bastionary_providers{{kind="sms"}} {m["providers_sms"]}',
            f'bastionary_providers{{kind="email"}} {m["providers_email"]}',
            "# HELP bastionary_requests_total Total HTTP requests served since boot",
            "# TYPE bastionary_requests_total counter",
            f'bastionary_requests_total {m["requests_total"]}',
            "# HELP bastionary_requests_by_class HTTP requests by status class",
            "# TYPE bastionary_requests_by_class counter",
            f'bastionary_requests_by_class{{class="4xx"}} {m["requests_4xx"]}',
            f'bastionary_requests_by_class{{class="5xx"}} {m["requests_5xx"]}',
            "# HELP bastionary_commands_executed Total command executions by outcome",
            "# TYPE bastionary_commands_executed counter",
            f'bastionary_commands_executed{{outcome="ok"}} {m["commands_executed_ok"]}',
            f'bastionary_commands_executed{{outcome="err"}} {m["commands_executed_err"]}',
            "# HELP bastionary_command Per-command execution count",
            "# TYPE bastionary_command counter",
        ]
        for row in m["top_commands"]:
            c = row["command"].replace('"', '\\"')
            lines.append(f'bastionary_command{{command="{c}",outcome="ok"}} {row["ok"]}')
            lines.append(f'bastionary_command{{command="{c}",outcome="err"}} {row["err"]}')
        lines.append("# HELP bastionary_request_duration_seconds HTTP request latency")
        lines.append("# TYPE bastionary_request_duration_seconds histogram")
        for b, c in m["latency_buckets_s"].items():
            lines.append(f'bastionary_request_duration_seconds_bucket{{le="{b}"}} {c}')
        lines.append(
            f'bastionary_request_duration_seconds_bucket{{le="+Inf"}} {m["latency_count"]}'
        )
        lines.append(f'bastionary_request_duration_seconds_sum {m["latency_sum_s"]}')
        lines.append(f'bastionary_request_duration_seconds_count {m["latency_count"]}')
        lines.append("# HELP bastionary_users_total Number of user records in DB")
        lines.append("# TYPE bastionary_users_total gauge")
        lines.append(f'bastionary_users_total {m["users_total"]}')
        lines.append("# HELP bastionary_active_sessions Number of active (non-revoked, non-expired) sessions")
        lines.append("# TYPE bastionary_active_sessions gauge")
        lines.append(f'bastionary_active_sessions {m["active_sessions"]}')
        lines.append("# HELP bastionary_logins Login outcomes since boot")
        lines.append("# TYPE bastionary_logins counter")
        lines.append(f'bastionary_logins{{outcome="ok"}} {m["logins_ok"]}')
        lines.append(f'bastionary_logins{{outcome="fail"}} {m["logins_fail"]}')
        lines.append(f'bastionary_logins{{outcome="mfa_challenge"}} {m["logins_mfa_challenge"]}')
        lines.append(f'bastionary_logins{{outcome="blocked"}} {m["logins_blocked"]}')
        lines.append("")
        return PlainTextResponse("\n".join(lines), media_type="text/plain; version=0.0.4")
    return {
        "service": "bastionary",
        "uptime_seconds": m["uptime_seconds"],
        "commands_registered": m["commands_registered"],
        "providers": {
            "sms": m["providers_sms"],
            "email": m["providers_email"],
        },
        "requests": {
            "total": m["requests_total"],
            "4xx": m["requests_4xx"],
            "5xx": m["requests_5xx"],
        },
        "commands": {
            "ok": m["commands_executed_ok"],
            "err": m["commands_executed_err"],
            "top": m["top_commands"],
        },
        "latency_ms": _percentiles_ms(m),
        "users_total": m["users_total"],
        "active_sessions": m["active_sessions"],
        "logins": {
            "ok": m["logins_ok"],
            "fail": m["logins_fail"],
            "mfa_challenge": m["logins_mfa_challenge"],
            "blocked": m["logins_blocked"],
        },
    }


def _percentiles_ms(m: dict) -> dict:
    """Estimate p50/p95/p99 latency from cumulative histogram buckets."""
    total = m["latency_count"]
    if total == 0:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0, "count": 0}
    buckets = list(m["latency_buckets_s"].items())  # already ordered asc
    def q(p: float) -> float:
        target = total * p
        for b, c in buckets:
            if c >= target:
                return round(b * 1000, 2)
        return round(buckets[-1][0] * 1000, 2) if buckets else 0.0
    return {
        "p50": q(0.50),
        "p95": q(0.95),
        "p99": q(0.99),
        "count": total,
    }

@app.get("/api/info", tags=["root"])
async def api_info():
    return {
        "service": "Bastionary",
        "description": "Self-hosted identity platform: authentication, SSO/SCIM, licensing, and update delivery.",
        "docs": "/api/docs",
        "status": "online",
    }

# Error handlers - sanitizing handlers in app/error_handlers.py
from error_handlers import register_error_handlers
register_error_handlers(app)

if __name__ == "__main__":
    port = getattr(settings, 'PORT', 8000)
    host = getattr(settings, 'HOST', '127.0.0.1')
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )
