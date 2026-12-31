import os
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings

_APP_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_DB = f"sqlite+aiosqlite:///{(_APP_DIR / 'bastion.db').as_posix()}"


class Settings(BaseSettings):
    app_name: str = "Bastionary"
    app_version: str = "0.6.0"
    debug: bool = False
    # Log every SQL statement (very noisy). Separate from debug so the quick start stays readable.
    sql_echo: bool = False

    # License-key prefix — set per deployment to brand issued keys (e.g. ACME -> ACME-XXXX-...).
    license_key_prefix: str = "SF"
    offline_grace_days: int = 7  # days an offline licence file keeps working past expiry

    # Keep (app storage, sync, search, realtime). Files live under keep_storage_dir.
    keep_storage_dir: str = "data/keep"
    keep_max_object_bytes: int = 25 * 1024 * 1024  # one stored object
    keep_storage_quota_bytes: int = 1024 ** 3  # per tenant; 0 means no limit

    # Database
    database_url: str = _DEFAULT_DB

    # JWT
    jwt_secret: str = "CHANGE-ME-IN-PRODUCTION-use-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30
    refresh_token_sliding_window: bool = False
    refresh_token_sliding_window_days: int = 30

    # API
    api_prefix: str = "/api/v1"
    app_url: str = "http://localhost:8400"
    # NOTE: Do NOT use ["*"] with allow_credentials=True — browsers reject it.
    # Empty by default: the web app is served from app_url, so it needs no CORS.
    # List other origins that call the API from a browser, e.g. a separate
    # front-end or a local dev server: BASTION_CORS_ORIGINS=["http://localhost:5173"]
    cors_origins: list[str] = []

    # SAML post-SSO redirect allowlist — extra origins permitted as a SAML
    # ACS return_url target, beyond cors_origins / app_url / the SP ACS origin.
    # Origins NOT on the combined allowlist are rejected to prevent token
    # exfiltration via an attacker-controlled RelayState (open redirect).
    saml_allowed_return_origins: list[str] = []
    # Off: a SAML sign-in may not take over an existing password or social
    # account that merely has the same email address.
    saml_allow_account_linking: bool = False

    # Rate limiting
    rate_limit_per_minute: int = 120
    # API calls per hour: per IP before sign-in, and per signed-in person.
    rate_limit_anonymous_per_hour: int = 60
    rate_limit_user_per_hour: int = 3600
    trusted_proxies: list[str] = ["127.0.0.1", "::1"]

    # SOC 2 / Security controls
    # Fernet key for encrypting PII fields and hook secrets.
    # Generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    encryption_key: str = ""
    # Require active TOTP/WebAuthn to access /admin paths (SOC 2 CC6).
    # Default True per Step C debate convergent verdict (bfhc2 loop-01): an
    # env-var-flippable default is a footgun; admin routes must require MFA
    # by default. Override with BASTION_ADMIN_REQUIRE_MFA=false for dev-only
    # deploys that have no admin users yet.
    admin_require_mfa: bool = True
    # Admin sessions expire after this many hours of inactivity (SOC 2 CC6)
    admin_session_ttl_hours: int = 4

    # Email — multi-provider
    email_provider: str = "smtp"  # smtp | sendgrid | postmark | mailgun | aws_ses | resend | cloudflare
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@example.com"
    # Canonical outbound sender override (BASTION_EMAIL_FROM). When set, it wins
    # over every provider's own from-address (smtp_from/sendgrid_from/etc.), so
    # swapping the public sender (e.g. to a role alias) is a single config flip.
    email_from: str = ""

    sendgrid_api_key: str = ""
    sendgrid_from: str = ""

    postmark_server_token: str = ""
    postmark_from: str = ""

    mailgun_api_key: str = ""
    mailgun_domain: str = ""
    mailgun_base_url: str = "https://api.mailgun.net"
    mailgun_from: str = ""

    aws_ses_region: str = ""
    aws_ses_from: str = ""

    resend_api_key: str = ""
    # Cloudflare outbound Email Sending (not inbound Email Routing).
    cloudflare_account_id: str = ""
    cloudflare_email_token: str = ""
    cloudflare_from: str = ""
    resend_from: str = ""
    # Signing secret of the Resend webhook endpoint ("whsec_...").
    resend_webhook_secret: str = ""

    # SMS — multi-provider
    sms_provider: str = "http"  # http | twilio | vonage | aws_sns | messagebird | plivo
    sms_provider_url: str = ""  # Legacy generic HTTP webhook
    sms_api_key: str = ""  # Legacy generic HTTP webhook key

    # Twilio
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""

    # Vonage (Nexmo)
    vonage_api_key: str = ""
    vonage_api_secret: str = ""
    vonage_from: str = ""

    # AWS SNS
    aws_region: str = ""
    aws_sns_region: str = ""
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""

    # MessageBird
    messagebird_api_key: str = ""
    messagebird_originator: str = ""

    # Plivo
    plivo_auth_id: str = ""
    plivo_auth_token: str = ""
    plivo_from_number: str = ""

    # OAuth — Social Login
    google_client_id: str = ""
    google_client_secret: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""
    discord_client_id: str = ""
    discord_client_secret: str = ""
    twitter_client_id: str = ""
    twitter_client_secret: str = ""
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""
    slack_client_id: str = ""
    slack_client_secret: str = ""
    gitlab_client_id: str = ""
    gitlab_client_secret: str = ""
    gitlab_base_url: str = "https://gitlab.com"  # Self-hosted GitLab support
    bitbucket_client_id: str = ""
    bitbucket_client_secret: str = ""
    twitch_client_id: str = ""
    twitch_client_secret: str = ""
    spotify_client_id: str = ""
    spotify_client_secret: str = ""
    amazon_client_id: str = ""
    amazon_client_secret: str = ""
    salesforce_client_id: str = ""
    salesforce_client_secret: str = ""
    yahoo_client_id: str = ""
    yahoo_client_secret: str = ""
    auth0_client_id: str = ""
    auth0_client_secret: str = ""
    auth0_domain: str = ""
    microsoft_client_id: str = ""
    microsoft_client_secret: str = ""
    microsoft_tenant: str = "common"  # 'common' = multi-tenant; 'organizations'; or specific tenant GUID
    facebook_client_id: str = ""
    facebook_client_secret: str = ""
    apple_client_id: str = ""
    apple_team_id: str = ""
    apple_key_id: str = ""
    apple_private_key: str = ""  # PEM-encoded ECDSA P-256 key for client_secret JWT signing

    # Email OTP
    email_otp_expiry_minutes: int = 10
    email_otp_length: int = 6

    # Guest auth
    guest_token_expire_hours: int = 24

    # Superadmin bootstrap
    superadmin_email: str = "admin@bastionary.dev"
    superadmin_password: str = "CHANGE-ME"

    # Session-bound access tokens: a first-party access JWT without a `sid`
    # claim is rejected, so every token dies with its session (logout, revoke,
    # password reset). Every sign-in path issues sid-bound tokens. False only
    # re-admits sidless tokens, with a warning in the log.
    require_session_bound_tokens: bool = True
    # Pre-auth hooks that cannot answer (network error, non-2xx) deny by
    # default. True lets requests through instead; use only to recover from
    # an outage of the hook's own service.
    auth_hooks_fail_open: bool = False

    # The relay socket /api/ws/messenger has no first-party client; it stays
    # closed unless switched on here.
    messenger_ws_enabled: bool = False
    # Managed-service start commands run on the host. They run only when this
    # is set (BASTION_ALLOW_SERVICE_CMDS=true).
    allow_service_cmds: bool = False

    # Public registration — allow anyone to create an account via /api/auth/register.
    # Unset, it follows debug: on while you try Bastionary on your own machine,
    # off on a server, where only administrators create accounts. Set
    # BASTION_ENABLE_PUBLIC_REGISTRATION=true or false to choose yourself.
    enable_public_registration: bool | None = None

    # Sign-in location checks (impossible travel). Off unless you set a lookup
    # URL: each sign-in IP is sent to that service. Use {ip} for the address,
    # e.g. BASTION_GEOIP_LOOKUP_URL=https://ipapi.co/{ip}/json/ or your own server.
    geoip_lookup_url: str = ""

    # Metrics endpoint auth — set a non-empty token to require X-Metrics-Token header.
    # Empty string (default) leaves the endpoint open; production MUST set this.
    metrics_token: str = ""

    # Product downloads (services.download_links). Product.download_url names an
    # object ("s3://bucket/key" or a bare key) in this S3-compatible bucket; the
    # serve route redirects to a 5-minute SigV4 presigned GET. Endpoint empty =
    # AWS (virtual-host style); set it for R2/MinIO/B2 (path style).
    download_s3_bucket: str = ""
    download_s3_region: str = "us-east-1"
    download_s3_endpoint: str = ""
    download_s3_access_key_id: str = ""
    download_s3_secret_access_key: str = ""
    # A plain http(s) download_url is a public permanent URL. It is refused
    # unless this is true (BASTION_ALLOW_PUBLIC_DOWNLOAD_URL), and then logged.
    allow_public_download_url: bool = False

    # Optional licence sales (docs/LICENCE-SALES.md). Off by default: Bastionary
    # sells nothing itself. sales_products maps a product slug to its Stripe price
    # and return settings; see the doc for the keys.
    sales_enabled: bool = False
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    sales_products: dict = {}
    # Payment providers for seller checkouts (app/payments): {"stripe": {"secret_key",
    # "webhook_secret", "products": {slug: {...price}}}, "paddle": {...}, ...}.
    # Secrets live in the environment, never in git.
    payment_providers: dict = {}
    # In-app feedback (FEEDBACK.SUBMIT): where a notice of each new report goes. Empty = none.
    feedback_notify_email: str = ""

    # FGA decision log (W10): one row per check, kept this many days.
    fga_log_decisions: bool = True
    fga_decision_log_days: int = 30

    model_config = {"env_prefix": "BASTION_", "env_file": ".env"}

    @model_validator(mode="after")
    def _registration_follows_debug(self) -> "Settings":
        if self.enable_public_registration is None:
            self.enable_public_registration = self.debug
        return self


_INSECURE_DEFAULTS = {
    "jwt_secret": "CHANGE-ME-IN-PRODUCTION-use-openssl-rand-hex-32",
    "superadmin_password": "CHANGE-ME",
}


def _validate_production_settings(s: Settings) -> None:
    """Reject insecure defaults when debug is off."""
    if s.debug:
        return
    violations = [
        name for name, default in _INSECURE_DEFAULTS.items()
        if getattr(s, name) == default
    ]
    if violations:
        raise SystemExit(
            f"FATAL: insecure default(s) in production: {', '.join(violations)}. "
            "Set BASTION_JWT_SECRET and BASTION_SUPERADMIN_PASSWORD env vars "
            "or enable debug mode."
        )

    # An empty administrator password would create an account anyone can enter.
    if not (s.superadmin_password or "").strip():
        raise SystemExit(
            "FATAL: BASTION_SUPERADMIN_PASSWORD is empty. Set a long, unique password."
        )

    # JWT secret must be long enough to resist brute-force (HS256 signing key).
    if len(s.jwt_secret or "") < 32:
        raise SystemExit(
            "FATAL: BASTION_JWT_SECRET is too short (<32 chars) for production. "
            "Generate a strong secret, e.g. `openssl rand -hex 32`."
        )

    # Without a key, field-level encryption stores PLAINTEXT and hook secrets
    # fall back to a key derived from the JWT secret. Refuse to start instead.
    if not getattr(s, "encryption_key", ""):
        raise SystemExit(
            "FATAL: BASTION_ENCRYPTION_KEY is not set. Without it LDAP bind "
            "passwords, TOTP seeds and encrypted PII are stored in plaintext. "
            "Generate one with `python -c \"from cryptography.fernet import "
            "Fernet; print(Fernet.generate_key().decode())\"`."
        )


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    _validate_production_settings(s)
    return s
