"""Every on/off switch in the code, with its kind, owner and sunset.

These are the operator's switches: settings in config.py and the few
environment variables read directly. (Tenant feature flags stored in the
database by services.feature_flags are product data, not code switches.)

Kinds:
  ops       a lasting operational control (debug output, logging, recovery)
  security  a lasting safety control; its safe value is the default
  product   a lasting product choice the operator makes for the deployment
  release   temporary, for moving from old behaviour to new; must carry a
            sunset date, and CI fails once the date has passed, so the
            switch is removed (or re-dated with a reason) instead of lingering

tests/auto/test_flag_registry.py keeps this list and the code in step.
"""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Flag:
    name: str
    kind: str
    owner: str
    purpose: str
    sunset: date | None = None


KINDS = ("ops", "security", "product", "release")

FLAGS: tuple[Flag, ...] = (
    Flag("debug", "ops", "platform", "Developer mode: relaxed startup checks and verbose errors"),
    Flag("sql_echo", "ops", "platform", "Log every SQL statement"),
    Flag("fga_log_decisions", "ops", "authz", "Keep one decision-log row per FGA check"),
    Flag("auth_hooks_fail_open", "ops", "auth", "Let requests through when a pre-auth hook cannot answer"),
    Flag("admin_require_mfa", "security", "auth", "Administrators must have MFA"),
    Flag("allow_service_cmds", "security", "platform", "Allow managed-service start commands on the host"),
    Flag("DISABLE_HSTS", "security", "platform", "Drop the HSTS header (local HTTP only)"),
    Flag("saml_allow_account_linking", "security", "auth", "A SAML sign-in may take over an account with the same email"),
    Flag("enable_public_registration", "product", "auth", "Anyone may create an account"),
    Flag("refresh_token_sliding_window", "product", "auth", "Each refresh extends the refresh token's life"),
    Flag("messenger_ws_enabled", "product", "messaging", "Open the /api/ws/messenger relay socket"),
    Flag("BASTION_SMTP_ENABLED", "product", "mail", "Flow-engine email steps send real mail"),
    Flag("BASTION_VPN_HTTP_FALLBACK", "product", "risk", "VPN detection may ask a plain-HTTP lookup service"),
    Flag(
        "require_session_bound_tokens", "release", "auth",
        "False re-admits access tokens issued before sid binding",
        sunset=date(2027, 6, 30),
    ),
)
