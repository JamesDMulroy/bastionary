# Changelog

## Unreleased
- Bastionary Mail is now part of Bastionary, in `clients/mail/`: a web mail client, an iPhone and Android app and a push relay, signing in with Bastionary accounts. A new admin page, `/mail`, registers both clients and prints their settings (`docs/MAIL.md`). Mail is stored and delivered by Bastionary Mail's own server, `servers/mail/` (JMAP, SMTP in and out, DKIM, SPF and DMARC checks, Sieve filters, calendars), which signs people in with their Bastionary account.
- Security: passkey registration now decodes the attestation as CBOR and checks the relying-party hash at its real place in the authenticator data. Before, a matching 32-byte run anywhere in the blob was accepted.
- Security: Resend webhooks are verified the way Resend signs them (Svix: HMAC-SHA256 over id, timestamp and body, five-minute window). The old check could never pass, so every Resend event was refused. Set the secret in `BASTION_RESEND_WEBHOOK_SECRET`.
- Security: every HTML page is served with the strict content policy (no inline script, no plugins, no framing), and every response gets a `Permissions-Policy` that turns off camera, microphone, location, payment and device access, leaving passkeys on.
- Security: `%`, `_` and `\` in search text are escaped in every SQL `LIKE` pattern (`utils/sql_like.py`), so a search for `%` no longer matches everything.
- Webhooks from every delivery path now also carry `X-Bastionary-Signature: t=<unix>,v1=<hex>`, signed over `<t>.<body>`. Check it and reject old timestamps to stop replayed deliveries; `X-Webhook-Signature` is still sent.
- Error responses carry a `request_id` (the same value as the `X-Security-Request-ID` header), and JSON log lines carry it too, so a reported error can be found in the logs.
- The Docker image is built in two stages and runs as an unprivileged user, with data under the `/app/data` volume and a health check. `docker-compose.yml` keeps that volume.
- Removed the unused `deploy/`, `k8s/`, `helm/` and `migrations/` folders, the feature-flag stubs and the old admin prototype. Migrations live in `app/alembic/`.
- Renamed the `task12_patch` modules to `account_tools`; the routes are under `/account-tools-service`.
- Added a `pre-commit` setup: private-key and secret scanning (gitleaks), YAML and merge-conflict checks, and ruff.

## 0.6.0 - 2026-12-28
- Fixed: a fresh install was missing about 25 tables, among them `auth_hooks`, so every sign-in failed with an internal error. The setup step now creates every table the app defines, migration `a915fa0a2026` adds any table an existing install is missing, and a test fails if a new table is left out.
- Public OIDC clients for apps that cannot keep a secret, such as phone apps: register with `token_endpoint_auth_method: "none"`; they sign in and refresh with S256 PKCE and no secret, and cannot use machine grants or introspection (`docs/OIDC-CLIENTS.md`).
- OIDC discovery is also served at the issuer's root, `/.well-known/openid-configuration`, as the OpenID Discovery spec requires.
- Removed `POST /api/provision/setup` and `GET /api/provision/my-apps`, left over from the hosted service. They always failed (their table never existed) and let any signed-in user register a sign-in client that skipped the consent screen. Register clients with `POST /api/oidc/register` (`docs/OIDC-CLIENTS.md`).
- Fixed: after a client secret was rotated, the old secret stopped working at once instead of at the end of its grace period.
- Keep, a backend for apps built on Bastionary, now runs inside the main app under `/api/keep/v1` (`docs/KEEP.md`): per-tenant object storage with quotas, offline-first sync, full-text search, realtime channels with presence, and sharing through authorization tuples. Realtime runs as a single worker; `docs/KEEP.md` shows how to run it beside a multi-worker API.
- **Breaking:** the old Keep integration routes are removed: `POST /api/rebac/check`, `GET /api/license/{tenant}`, `POST /api/audit/append` and `GET /api/sessions/revocation-stream`. For access checks use `POST /api/authz/v1/check` or the AuthZEN `/api/access/v1/evaluation`; Keep now checks access, writes its audit rows and closes revoked sockets itself.
- Optional seller payments through your own Stripe, Paddle, PayPal, Lemon Squeezy or Coinbase Commerce account (`docs/PAYMENTS.md`): a verified webhook per provider issues a licence on purchase and revokes it on refund or cancel; `PAYMENT.PROVIDERS`, `PAYMENT.CHECKOUT`, `PAYMENT.PORTAL`, `PAYMENT.REFUND` and `PAYMENT.CANCEL` commands. Off until a provider is configured.
- Admin pages for trials (`/trials`) and offline activation (`/offline`: issue, release and check signed licence files).
- The command-line client gains `trial`, `payment` and `offline` command groups.
- New user guides: `user-docs/licensing.md` and `user-docs/selling-and-updates.md`.
- Fine-grained authorization: relationship tuples, an authorization model, and the `/api/authz/v1` decision API (check, batch-check, explain, expand, list objects and subjects).
- Tuples can expire; listings page with a cursor; a sweep removes expired tuples; a change feed and consistency tokens let callers read their own writes.
- API keys can be narrowed with scopes: `decision-only`, `read-only`, `tuple-writer`, `policy-admin`, `auditor` (`docs/SCOPES-PERMISSIONS.md`). Keys without them keep full access.
- Authorization decisions are logged (who asked, what, the answer, how long it took), kept 30 days by default (`BASTION_FGA_DECISION_LOG_DAYS`, off with `BASTION_FGA_LOG_DECISIONS=false`), and exported as JSONL or CEF for a SIEM (`GET /api/fga/decisions/export`).
- Before publishing a model change, admins can lint it (`POST /api/fga/model/analyze`), see which relations it widens or narrows (`/diff`), and see which existing users would gain or lose access (`/impact`). A `policy-admin` key may lint and diff; `/impact` shows tuple data, so it needs `read-only` or `tuple-writer`.
- The authorization admin page now edits the model (validate, lint, diff, tuple impact, save, version history, rollback) and shows the decision log with filters, paging and JSONL/CEF export.
- An OpenID AuthZEN 1.0 interface (`/api/access/v1/evaluation`, `/evaluations`, `/search/subject`, `/search/resource`, `/search/action`, metadata at `/.well-known/authzen-configuration`) so standard policy enforcement points can ask Bastionary for decisions (`docs/AUTHZEN.md`).
- Client libraries for the access API with no third-party dependencies: Python (`sdk/python`, package `bastionary_authz`) and JavaScript/TypeScript (`sdk/ts`), covering checks, tuples and the model (`docs/SDKS.md`).
- Optional licence sales through your own Stripe account (off by default; `docs/LICENCE-SALES.md`): guest checkout, a signed webhook that issues one licence per paid order, app activation tokens, a launch offer, in-app feedback, and download links after purchase (`CHECKOUT.CLAIM_ENTITLEMENT`, `DOWNLOAD.CLAIM_WITH_LICENSE`, `DOWNLOAD.GET_URL`).
- No browser origin may call the API until you allow it: `BASTION_CORS_ORIGINS` is empty by default. List your own sites there, and `http://tauri.localhost` if a Tauri desktop app on Windows needs the API.
- First open-source release: self-hosted identity, SSO/SCIM, authorization, licensing, feature flags and audit.
- The browser client now lives in this repository (`sdk/js/`), with its generator (`scripts/generate_bastion_js.py`) and a test that fails when its command table falls behind the server.
- A fresh install sets itself up on first start: default roles, permissions and the first administrator (password from `BASTION_SUPERADMIN_PASSWORD`). No separate seed step, and it works in the Docker image. An administrator is never created with the placeholder password.
- `docker-compose.yml` no longer ships default secrets: `BASTION_JWT_SECRET` and `BASTION_SUPERADMIN_PASSWORD` must be set.
- `WEBHOOK.REGISTER` answers `VALIDATION_ERROR` with the reason for a refused URL or unknown event, instead of an internal error.
- Removed the hosted-service billing, payment, subscription, trial and affiliate code.
