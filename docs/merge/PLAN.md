# Merge plan: Keep, Keyary, Wardary and Bastionary Mail into Bastionary

Status: done 2026-12-29. Keep, Keyary and Wardary landed 2026-12-28; Bastionary
Mail landed 2026-12-29. Tracking item: BS-MERGE.

## Decisions

- **Licence.** Bastionary is free and open source under MIT. The same owner holds
  the copyright to all four source products (Keep: ELv2, Keyary: proprietary,
  Wardary: Apache-2.0, Mail: proprietary). Every file merged in is relicensed to
  MIT with the Bastionary header. Third-party notices (for example
  class-variance-authority, Apache-2.0) are kept in ATTRIBUTION.md.
- **One app, in-process.** Merged code calls Bastionary services directly. Every
  HTTP client a source product used to reach Bastionary (Keep's
  `bastionary_client`, Wardary's OIDC login, Keyary's OIDC adapter) is dropped.
- **No duplicate infrastructure.** Each product's own key store, audit table,
  rate limiter, metrics, Docker, Helm, CI, marketing site and governance files
  are dropped; Bastionary's equivalents serve.
- **Migrations** use Bastionary's own scheme (`migrations/*.sql` plus Alembic
  where already used). No source product's migration history is carried over.
- **Order:** Wardary engine first (it replaces the FGA core Keep's ACLs depend
  on), then Keyary gaps, then Keep, then Mail.
- **F6 (VaultSync).** VaultSync stays a separate product with its own login
  (owner rule 2026-11-27: products own their login). It is not merged here.

## How each piece is done

One file or module per piece, test first, through the worker gate
(`piece.ps1`). The lead integrates, runs the suite, commits, exports and ships
in batches. A piece is done when its named test passes in the full suite.

## Wardary (fine-grained authorization)

1. Vendor the engine into `app/authz_engine/` with its 67 tests; add PyYAML.
2. Migration `a907fa0a2026`: tuple time-bound columns, engine indexes and
   unique key on `fga_tuples`, plus `fga_models` and `fga_policies`.
   `fga_model_versions` comes with piece 5, `fga_change_events` with piece 8.
3. The engine's SQL store maps `fga_tuples` directly
   (`authz_engine/persistence.py`); `FGATuple` is the same model.
4. `fga_service.check` and `fga_explain.explain_check` answer through the
   engine, same signatures. `expand` stays a plain tuple read.
5. `app/routers/fga_model.py`: get, put, validate, versions, rollback.
6. `app/routers/authz_v1.py`: check, batch-check, explain, expand,
   list-objects, list-subjects, context tuples.
7. Tuple expiry and cursor paging.
8. Change events, watch and consistency tokens.
9. API-key scopes (`services/api_key_scopes.py`): `decision-only`,
   `read-only`, `tuple-writer`, `policy-admin` and `auditor` narrow an X-API-Key
   to the authorization routes and commands they name. A key with none of them
   keeps its owner's full access; the old names (`read`, `write`, ...) never
   restrict.
10. Decision log (`fga_decision_logs`, migration `a910fa0a2026`): one row per
    check with outcome, matched rule, user, API key and latency, never the
    request context. `GET /fga/decisions` pages it; `GET /fga/decisions/export`
    gives JSONL or CEF. Kept `BASTION_FGA_DECISION_LOG_DAYS` (30) days;
    `BASTION_FGA_LOG_DECISIONS=false` turns it off.
11. Model review (`routers/fga_review.py`, `services/fga_impact.py`):
    `POST /fga/model/analyze` lints a model, `/diff` labels each changed
    relation widened, narrowed or changed, and `/impact` replays the stored
    tuples against both models and lists the decisions that flip. Nothing
    is stored; capped at 5,000 tuples and 3,000 checks.
12. UI folded into `app/hosted/fga.html`: a model editor (validate, analyze,
    diff against the live model, tuple impact, save, version history and
    rollback; `static/hosted/fga-model.js`) and the decision log with filters,
    paging and JSONL/CEF export (`static/hosted/fga-decisions.js`).
13. AuthZEN adapter at `/api/access/v1` (evaluation, evaluations with the
    three batch semantics, subject/resource/action search) and its metadata
    at `/.well-known/authzen-configuration`; see `docs/AUTHZEN.md`.
14. First-party SDKs for the access surface, with no third-party dependencies:
    `sdk/python` (package `bastionary_authz`, standard library only) and
    `sdk/ts` (ES module on `fetch`). They cover `/authz/v1` (check,
    batch-check, list-objects), `/fga` tuples (write, delete, read) and
    `/fga/model` (get, put, validate), unwrap the `{ok, data}` envelope and
    raise one error type carrying status, code and message. Wardary's Go,
    Java, .NET and Rust SDKs called routes Bastionary does not have
    (policies, namespaces, management audit), so they are not carried;
    those languages use the standard AuthZEN interface (item 13) until a
    port is asked for. Framework integrations come later, one per piece.
15. Later: access requests, gRPC, mTLS (SCIM only if Bastionary lacks it).

## Keyary (licensing and payments)

1. Migration: licence columns (tenant, purchase type, provider ids,
   concurrent limit, last payment failure).
2. Tenancy model and guard.
3. Trials: `TRIAL.CREATE`, `TRIAL.EXTEND`, `TRIAL.STATUS`.
4. Offline activate, deactivate and verify.
5. `app/payments/base.py` provider registry; Stripe wrapped as an adapter.
6. Paddle, LemonSqueezy, PayPal and Coinbase adapters, one per piece.
7. Webhook processor at `/webhook/{provider}` with the existing idempotency
   tables.
8. `PAYMENT.*` commands.
9. `ROLE.*` commands and a capability-first dispatch gate. Already covered:
   Bastionary checks a command's permissions before it validates or runs it,
   and its role commands carry the same no-escalation guard. Keyary's
   `ROLE.GRANT`, `ROLE.REVOKE`, `ROLE.LIST_GRANTS` and `ROLE.MY_CAPABILITIES`
   are `PERM.ASSIGN_ROLE`, `PERM.REMOVE_ROLE`, `PERM.USER_PERMS` (for a
   user) and `PERM.USER_PERMS` (for yourself); no second set of names.
10. Static admin pages: trials, offline, roles, entitlements, versions, billing.
    Done (K10): `/trials` and `/offline` are new; roles, entitlements and
    versions pages already existed. No billing page: the hosted pages sell
    nothing (a test bans payment wording in them), so seller payments stay in
    the API and the CLI.
11. CLI groups: trial, payment, offline. Done (K11): `bastionary trial`,
    `bastionary payment`, `bastionary offline`.
12. Customer documents folded into the user docs. Done (K12):
    `user-docs/licensing.md`, `user-docs/selling-and-updates.md` and
    `docs/PAYMENTS.md`; Keyary's branding, identity-adapter and release-note
    pages are dropped (no longer true here).

## Keep (storage, sync, realtime, search)

1. Storage objects table and model.
2. Sync deltas and cursors.
3. `keep_tenant`: tenant from the signed-in user and organisation.
4. Storage backend (MinIO) and ACLs through `fga_service`.
5. Storage router under `/api/keep/storage`.
6. Sync engine and router, last-writer-wins, with an idempotency key.
7. Audit events into Bastionary's audit log.
8. Realtime fan-out, closed on session revocation.
9. Search (Meilisearch with a full-text fallback).
10. Licence quota middleware reading Bastionary licences.
11. Postgres proxy, last; fix pool reuse and identifier quoting first.
12. TypeScript and Python SDKs under `sdk/`.
13. Docs folded into the user docs.

New dependencies: minio, meilisearch, websockets (pip-audit clean before
landing). Data to carry: 5 audit events and 1 search document. After the
merge, retire `keep-staging.service`, `sf-pg-keep` and the Keep Caddy hosts
(redirect keep.bastionary.com to the app).

## Bastionary Mail (webmail and mobile clients)

Status: done 2026-12-29. The web and phone clients live in `clients/mail/`
with no known vulnerabilities (`pnpm audit`), and their message view,
attachment download and sign-in handling passed a security review.

1. Done. Licence scan of the pnpm lockfile: no GPL or AGPL, no openpgp. The
   one LGPL part (sharp's libvips, loaded unmodified by Next.js) is disclosed
   in ATTRIBUTION.md. Sentry was removed: its CLI is not open source.
2. Done. Clean copy into `clients/mail/` as its own pnpm workspace, without
   `_archive` and generated docs.
3. Done. MIT in every package.json; notices merged into ATTRIBUTION.md.
4. Done. The web and mobile OIDC clients register on your own server
   (PKCE, public client for the phone app); see `docs/MAIL.md`.
5. Done. `app/hosted/mail.html` at `/mail`, with a nav link.
6. Done. `scripts/check-mail.sh` installs, audits, lints, tests, type-checks
   and builds the mail workspace.
7. Done. The empty `packages/ui` stub is gone; `infra/push-relay` stays (the
   push relay operators run themselves).
8. Done. Web build and smoke test pass from the merged tree.

The Stalwart mail server stays a separate process (AGPL-3.0); none of its code
or templates is copied into this repo.
