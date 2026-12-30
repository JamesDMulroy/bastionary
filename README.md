# Bastionary

Free, open-source, self-hosted identity, authorization and licensing for your apps.
You run it on your own infrastructure and you own your data.

There is no hosted service and nothing to sign up for: you download it and run it on your own
Linux server, with Docker or Python 3.12 and PostgreSQL 16.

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
BASTION_DEBUG=true BASTION_SUPERADMIN_PASSWORD='choose-a-password' uvicorn main:app --port 8000
curl http://localhost:8000/health
```

The first start on an empty database sets everything up: tables, default roles and permissions, and the first
administrator. Sign in at `http://localhost:8000/login` with `admin@bastionary.dev` (change it with
`BASTION_SUPERADMIN_EMAIL`) and the password you set. Use a long password you use nowhere else: if `BASTION_SUPERADMIN_PASSWORD` is unset or shorter
than 12 characters, no administrator is created; set it and start again.

`BASTION_DEBUG=true` enables insecure development defaults (SQLite, a throwaway JWT secret) and is for your own machine
only: never run a server other people can reach with it on. For anything real, set
`BASTION_JWT_SECRET` (32+ chars), `BASTION_SUPERADMIN_PASSWORD`, `BASTION_ENCRYPTION_KEY` and `BASTION_DATABASE_URL`
(PostgreSQL recommended). Bastionary's own base URL defaults to `http://localhost:8400` (override with
`BASTION_APP_URL`). See [docs/QUICKSTART.md](docs/QUICKSTART.md).

## Self-hosting

- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): PostgreSQL, systemd, nginx, TLS.
- `Dockerfile` and `docker-compose.yml`; Kubernetes manifests in `k8s/` and `helm/`.
- [docs/ENV-SETUP.md](docs/ENV-SETUP.md), [docs/BACKUP-STRATEGY.md](docs/BACKUP-STRATEGY.md), [docs/OPS-RUNBOOK.md](docs/OPS-RUNBOOK.md).
- Client libraries for Python and JavaScript/TypeScript: [docs/SDKS.md](docs/SDKS.md); any AuthZEN client works too ([docs/AUTHZEN.md](docs/AUTHZEN.md)).

## Developing

```bash
pip install -r requirements-dev.txt pytest pytest-asyncio httpx
pytest tests -q
```

A few tests need PostgreSQL and are skipped or error unless `TEST_DATABASE_URL` is set (see `tests/auto/test_security_alerts.py`).
Layout: the application is `app/` (`main.py`, `routers/`, `services/`, `models/`, `schemas/`, `commands/`), which is what the Dockerfile builds; `admin/` is the admin console, `cli/` the command-line client.
Browser client: [sdk/js/](sdk/js/) (one file, no dependencies, no package to install).
Docs: [docs/](docs/), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md).

## License

MIT (see [LICENSE](LICENSE)).
