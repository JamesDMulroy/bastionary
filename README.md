# Bastionary

Free, open-source, self-hosted identity, authorization and licensing for your apps.
You run it on your own infrastructure and you own your data.

There is no hosted service and nothing to sign up for: you download it and run it on your own
Linux server, with Docker or Python 3.12 or newer and PostgreSQL 16.

Bastionary is a FastAPI backend that gives your product:

- **Authentication**: passwords, JWT access/refresh tokens, MFA (TOTP, email OTP, WebAuthn), magic links, API keys, device flow.
- **SSO and provisioning**: OIDC (as client and provider), SAML, SCIM 2.0, social login, enterprise connections.
- **Authorization**: RBAC, ABAC, fine-grained (FGA) policies, teams and organizations, tenant isolation.
- **Licensing**: license keys, activation and machine binding, floating licenses, entitlements, offline-friendly validation.
- **Feature flags**: runtime flags and per-tenant overrides.
- **Audit**: hash-chained audit log, export, retention, security alerts.
- **Mail**: Bastionary Mail, a web and phone mail client that signs in with Bastionary, in `clients/mail/` (`docs/MAIL.md`).

## Download

- Source and releases: <https://git.summitflux.com/summitflux-engineering/bastionary>
- GitHub mirror: <https://github.com/JamesDMulroy/bastionary>
- Documentation and project site: <https://bastionary.com>

```bash
git clone https://git.summitflux.com/summitflux-engineering/bastionary.git
# or
git clone https://github.com/JamesDMulroy/bastionary.git
```

Security reports: see [SECURITY.md](SECURITY.md).

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r app/requirements.txt
cd app
BASTION_DEBUG=true BASTION_SUPERADMIN_PASSWORD='choose-a-password' uvicorn main:app --port 8400
curl http://localhost:8400/health
```

The first start on an empty database sets everything up: tables, default roles and permissions, and the first
administrator. Sign in at `http://localhost:8400/login` with `admin@bastionary.dev` (change it with
`BASTION_SUPERADMIN_EMAIL`) and the password you set. Use a long password you use nowhere else: if `BASTION_SUPERADMIN_PASSWORD` is unset or shorter
than 12 characters, no administrator is created; set it and start again.

`BASTION_DEBUG=true` enables insecure development defaults (SQLite, a throwaway JWT secret) and is for your own machine
only: never run a server other people can reach with it on. To see every SQL statement in the log, add
`BASTION_SQL_ECHO=true`. For anything real, set
`BASTION_JWT_SECRET` (32+ chars), `BASTION_SUPERADMIN_PASSWORD`, `BASTION_ENCRYPTION_KEY` and `BASTION_DATABASE_URL`
(PostgreSQL recommended). Bastionary's own base URL defaults to `http://localhost:8400` (override with
`BASTION_APP_URL`). The API allows 60 calls an hour per address before sign-in and 3,600 an hour per signed-in
person; change them with `BASTION_RATE_LIMIT_ANONYMOUS_PER_HOUR` and `BASTION_RATE_LIMIT_USER_PER_HOUR`.
See [docs/QUICKSTART.md](docs/QUICKSTART.md).

### Who can sign up

Your server, your users. On a server (debug off), only the administrator creates accounts, with
`POST /api/admin/users/bulk/import/csv`, one row per user (columns `email`, `username`, optional `password`),
and the sign-in page has no Create account tab. To let anyone who can reach your instance sign up
(`/api/auth/register` and the Create account link), set `BASTION_ENABLE_PUBLIC_REGISTRATION=true`.
In debug mode, for trying it on your own machine, sign-up is on unless you set it to `false`.

The built-in sign-in page offers email and password, passkeys and MFA. Google and GitHub sign-in are API routes
for your own app (`/api/auth/social/google` and its callback, which returns the session as JSON); the built-in page
has no Google button.

## Self-hosting

- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): PostgreSQL, systemd, nginx, TLS.
- `Dockerfile` and `docker-compose.yml` (API plus PostgreSQL 16; the image runs as an unprivileged user).
- [docs/DOCKER-QUICKSTART.md](docs/DOCKER-QUICKSTART.md): one-command install with Docker Compose; [docs/QUICKSTART.md](docs/QUICKSTART.md): first steps after install.
- Client libraries for Python and JavaScript/TypeScript: [docs/SDKS.md](docs/SDKS.md); any AuthZEN client works too ([docs/AUTHZEN.md](docs/AUTHZEN.md)).

## Developing

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest tests -q
```

A few tests need PostgreSQL and are skipped or error unless `TEST_DATABASE_URL` is set (see `tests/auto/test_security_alerts.py`).
Layout: the application is `app/` (`main.py`, `routers/`, `services/`, `models/`, `schemas/`, `commands/`), which is what the Dockerfile builds; the admin console is `app/hosted/` with its scripts in `app/static/hosted/`, and `cli/` is the command-line client.
Browser client: [sdk/js/](sdk/js/) (one file, no dependencies, no package to install).
Docs: [docs/](docs/), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md).

## License

MIT (see [LICENSE](LICENSE)).
