# Bastionary

Free, open-source, self-hosted identity, authorization and licensing for your apps.
You run it on your own infrastructure and you own your data.

Bastionary is a FastAPI backend that gives your product:

- **Authentication**: passwords, JWT access/refresh tokens, MFA (TOTP, email OTP, WebAuthn), magic links, API keys, device flow.
- **SSO and provisioning**: OIDC (as client and provider), SAML, SCIM 2.0, social login, enterprise connections.
- **Authorization**: RBAC, ABAC, fine-grained (FGA) policies, teams and organizations, tenant isolation.
- **Licensing**: license keys, activation and machine binding, floating licenses, entitlements, offline-friendly validation.
- **Feature flags**: runtime flags and per-tenant overrides.
- **Audit**: hash-chained audit log, export, retention, security alerts.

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
pip install -r requirements.txt
BASTION_DEBUG=true uvicorn main:app --port 8000
curl http://localhost:8000/health
```

`BASTION_DEBUG=true` enables insecure development defaults (SQLite, a throwaway JWT secret). For anything real, set
`BASTION_JWT_SECRET` (32+ chars), `BASTION_SUPERADMIN_PASSWORD`, `BASTION_ENCRYPTION_KEY` and `BASTION_DATABASE_URL`
(PostgreSQL recommended). Bastionary's own base URL defaults to `http://localhost:8400` (override with
`BASTION_APP_URL`). See [docs/QUICKSTART.md](docs/QUICKSTART.md).

## Self-hosting

- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): PostgreSQL, systemd, nginx, TLS.
- `Dockerfile` and `docker-compose.yml`; Kubernetes manifests in `k8s/` and `helm/`.
- [docs/ENV-SETUP.md](docs/ENV-SETUP.md), [docs/BACKUP-STRATEGY.md](docs/BACKUP-STRATEGY.md), [docs/OPS-RUNBOOK.md](docs/OPS-RUNBOOK.md).

## Developing

```bash
pip install -r requirements-dev.txt pytest pytest-asyncio httpx
pytest tests -q
```

A few tests need PostgreSQL and are skipped or error unless `TEST_DATABASE_URL` is set (see `tests/auto/test_security_alerts.py`).
Layout: `main.py` + `routers/` `services/` `models/` `schemas/` `commands/` at the root; `app/` is the packaged copy the Dockerfile builds.
Docs: [docs/](docs/), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md).

## License

MIT (see [LICENSE](LICENSE)).
