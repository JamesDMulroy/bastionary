# Security Policy

## Supported Versions

Version 0.6.x receives security fixes. Older versions do not.

## Reporting a Vulnerability

Use GitHub private vulnerability reporting: **https://github.com/JamesDMulroy/bastionary/security/advisories/new**

Do not open a public issue for a security vulnerability. This is the only private reporting channel.

Include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Your name/handle (for credit, if desired)

## Response

Volunteer maintainers handle reports on a best-effort basis. There is no paid SLA. We aim to acknowledge a report within 48 hours where possible. We target a fix for critical issues within 7 days. Other fixes are targeted for the next release.

## Coordinated disclosure

Please allow 90 days for coordinated disclosure, or disclose earlier once a fix is released. We will credit the reporter in the CHANGELOG if they want credit.

## Scope

In scope are code in this repository (`app/`, `cli/`, `sdk/`, `clients/mail`, and `servers/mail`) and the published container image.

Out of scope are someone else's deployment or its configuration, bastionary.com (a static site), volumetric denial of service, social engineering, findings that require a compromised host or admin account, and missing best-practice headers with no demonstrated impact.

## Safe harbour

We will not take legal action over good-faith research within this policy. Test only against your own install.

## Security Controls

| Control | Status | Reference |
|---------|--------|-----------|
| Encryption in transit (TLS 1.2+) | Terminated at the reverse proxy (Caddy in the reference deployment) | your proxy config |
| Encryption at rest (PII fields) | Available via `BASTION_ENCRYPTION_KEY` | `services/encryption.py` |
| Audit logging | All commands logged with IP + user agent | `models/audit.py` |
| Audit integrity | SHA-256 hash chain per row | `services/config_audit.py` |
| Config change auditing | All CONFIG.* commands recorded | `services/config_audit.py` |
| MFA for superadmins | On by default (`BASTION_ADMIN_REQUIRE_MFA`). A superadmin with no authenticator app (TOTP) enrolled can only sign in, sign out and enrol a factor; every other request, including `/api/v1/execute` commands and gRPC admin, gets 403 `MFA_REQUIRED` (SCIM answers 401). Until enrolment the superadmin's API keys are refused everywhere, enrolment included, and the realtime websocket does not open. Enrolling ends every session of that superadmin, so admin power only reaches a session that signed in with the code; the API keys work again. Once enrolled, password, social and passkey sign-ins ask for the code; SMS-code sign-in is refused for superadmins and for every account with an authenticator app; SAML sign-in relies on the identity provider's own MFA. A passkey alone does not count. Delegated admins who are not superadmins are not gated | `middleware/auth.py` (`get_current_user`), `routers/execute.py`, `routers/keep_realtime.py`, `services/mfa.py`, `services/sms_auth.py` |
| Admin session timeout | Configurable via `BASTION_ADMIN_SESSION_TTL_HOURS` | `config.py` |
| Rate limiting | Per-IP, per-minute via middleware | `middleware/rate_limit.py` |
| Bot detection | `SECURITY.BOT_DETECT` / `SECURITY.BOT_SCORE` | `services/bot_detection.py`, `routers/bot_detection.py` |
| Breached credential check | `SECURITY.HIBP_CHECK` (HaveIBeenPwned range API, k-anonymity) | `services/haveibeenpwned.py`, `services/breached_password_db.py` |
| HMAC-signed webhooks | All webhook deliveries | `services/webhook_dispatch.py` |
| CORS policy | Explicit origins, no wildcard | `config.py` |
| LIKE injection prevention | `%`, `_` and `\` escaped in every user-supplied LIKE pattern | `utils/sql_like.py` |
| Security headers | HSTS, CSP, X-Frame-Options | `middleware/security_headers.py` |
| Brute force protection | Login attempt rate limiting | `middleware/rate_limit.py` |
| Asymmetric JWT signing | RS256/ES256/EdDSA supported | `services/jwt_keys.py` |
| Token rotation | OIDC refresh token family rotation | `services/oidc_provider.py` |
| Principle of least privilege | Role-based access, fine-grained authz (FGA) | `services/fga_decisions.py`, `services/fga_changes.py` |

## Production Hardening Checklist

Before deploying to production:

- [ ] Set `BASTION_JWT_SECRET` (≥32 random bytes, not default)
- [ ] Set `BASTION_JWT_ALGORITHM=RS256` (asymmetric signing)
- [ ] Set `BASTION_ENCRYPTION_KEY` (Fernet key for PII encryption)
- [ ] Set `BASTION_SUPERADMIN_PASSWORD` (not "CHANGE-ME")
- [ ] Keep `BASTION_ADMIN_REQUIRE_MFA` on (the default) and enrol an authenticator app for every superadmin
- [ ] Configure `BASTION_CORS_ORIGINS` (not wildcard)
- [ ] Enable TLS via Caddy / reverse proxy
- [ ] Set `BASTION_DEBUG=false`
- [ ] Run `pip-audit` in CI/CD pipeline
- [ ] Set up audit log retention cron job
- [ ] Configure webhook signing secrets for all endpoints

## Dependency Vulnerability Scanning

```bash
pip-audit --requirement requirements.txt
```

Run it before every release and in your own CI.
