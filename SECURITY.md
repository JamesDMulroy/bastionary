# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 0.2.x (current) | Yes |
| < 0.2.0 | No |

## Reporting a Vulnerability

**Do not open a public issue for security vulnerabilities.**

Report security issues privately with GitHub private vulnerability reporting: **https://github.com/JamesDMulroy/bastionary/security/advisories/new**
(also published at https://bastionary.com/.well-known/security.txt)

Include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Your name/handle (for credit, if desired)

We respond within **48 hours** and aim to patch within **7 days** for critical issues.
Researchers who responsibly disclose will be credited in release notes.

## Security Controls (SOC 2 Type II Alignment)

| Control | Status | Reference |
|---------|--------|-----------|
| Encryption in transit (TLS 1.2+) | Enforced via Caddy reverse proxy | `Caddyfile` |
| Encryption at rest (PII fields) | Available via `BASTION_ENCRYPTION_KEY` | `services/encryption.py` |
| Audit logging | All commands logged with IP + user agent | `models/audit.py` |
| Audit integrity | SHA-256 hash chain per row | `services/config_audit.py` |
| Config change auditing | All CONFIG.* commands recorded | `services/config_audit.py` |
| MFA for admin paths | Optional via `BASTION_ADMIN_REQUIRE_MFA=true` | `middleware/admin_mfa.py` |
| Admin session timeout | Configurable via `BASTION_ADMIN_SESSION_TTL_HOURS` | `config.py` |
| Rate limiting | Per-IP, per-minute via middleware | `middleware/rate_limit.py` |
| Bot detection | `SECURITY.BOT_DETECT` / `SECURITY.BOT_SCORE` | `services/bot_detection.py` |
| Breached credential check | `SECURITY.HIBP_CHECK` (HaveIBeenPwned API) | `services/threat.py` |
| HMAC-signed webhooks | All webhook deliveries | `services/webhook_dispatch.py` |
| CORS policy | Explicit origins, no wildcard | `config.py` |
| LIKE injection prevention | Escaped in all search queries | `services/admin.py` |
| Security headers | HSTS, CSP, X-Frame-Options | `middleware/security_headers.py` |
| Brute force protection | Login attempt rate limiting | `middleware/rate_limit.py` |
| Asymmetric JWT signing | RS256/ES256/EdDSA supported | `services/jwt_keys.py` |
| Token rotation | OIDC refresh token family rotation | `services/oidc_provider.py` |
| Principle of least privilege | Role-based access, fine-grained authz (FGA) | `services/fga.py` |

## Production Hardening Checklist

Before deploying to production:

- [ ] Set `BASTION_JWT_SECRET` (≥32 random bytes, not default)
- [ ] Set `BASTION_JWT_ALGORITHM=RS256` (asymmetric signing)
- [ ] Set `BASTION_ENCRYPTION_KEY` (Fernet key for PII encryption)
- [ ] Set `BASTION_SUPERADMIN_PASSWORD` (not "CHANGE-ME")
- [ ] Set `BASTION_ADMIN_REQUIRE_MFA=true`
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

Run in CI on every merge to main. See `Makefile` target `security-scan`.

## Data Retention

See [docs/security/DATA-RETENTION-POLICY.md](docs/security/DATA-RETENTION-POLICY.md).
