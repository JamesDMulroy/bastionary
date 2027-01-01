# Repository layout

Where everything lives, and where this repository departs from the usual
project layout.

| Folder | What it holds |
|---|---|
| `app/` | The API server: routers, services, models, migrations (`app/alembic/`) and the hosted sign-in pages (`app/hosted/`). |
| `cli/` | The `bastionary` command-line tool. |
| `clients/` | End-user apps. `clients/mail/` is Bastionary Mail, the web mail client. |
| `servers/` | Servers that run beside the API. `servers/mail/` is the mail server. |
| `sdk/` | Client libraries for JavaScript, TypeScript and Python. |
| `config/` | Configuration read at start-up, such as rate limits. |
| `i18n/` | Translated interface strings, one file per language. |
| `scripts/` | Maintenance scripts: code generation, health checks, seeding. |
| `tests/` | Automated tests. `tests/auto/` runs in CI on every push. |
| `docs/` | Documentation for people who run or build on Bastionary. |
| `user-docs/` | Documentation for people who use an instance. |

## Departures from the usual layout

- **No `APP-SPEC.md`.** The product specification is kept outside this
  repository. What the code must do is pinned by the tests in `tests/auto/`,
  and the public behaviour is described in `docs/`.
- **`user-docs/` instead of `customer-documents/`.** Bastionary is free and
  has users, not customers, so the folder is named for them.
- **No `internal-documents/`.** Nothing about Bastionary is internal: every
  design decision that affects how it runs is in `docs/`, for example
  `docs/DATABASE-ACCESS.md`.
- **No `deploy/`, `k8s/` or `helm/`.** Bastionary runs two supported ways:
  with the `Dockerfile` and `docker-compose.yml` at the root (see
  `docs/DOCKER-QUICKSTART.md`), or as a systemd service behind a web server
  (see `docs/DEPLOYMENT.md`).
