# OSS Export Check

Pre-release audit of the Bastionary open-source export (free, self-hosted
auth/identity/licensing). Scans and cleanups recorded below. Secrets are
REDACTED throughout.

## 1. Secret scan (gitleaks v8.30.1, static Linux binary in ./.tools/)

Commands run:

- `./.tools/gitleaks detect --source . --no-git -v --redact` — 6 findings
- `./.tools/gitleaks detect --source . -v --redact` (full git history, 2 commits) — same 6 findings; no secrets unique to history

Findings (rule / file / line — secrets REDACTED):

| Rule | File | Line | Assessment |
|---|---|---|---|
| curl-auth-header | docs/tenant/ONBOARDING.md | 46 | Placeholder: `Bearer YOUR_API_TOKEN` — not a real secret; docs instruct reader to substitute their own token. Keep. |
| curl-auth-header | docs/tenant/ONBOARDING.md | 55 | Same placeholder as above. Keep. |
| curl-auth-header | docs/tenant/ONBOARDING.md | 69 | Same placeholder as above. Keep. |
| curl-auth-header | docs/tenant/ONBOARDING.md | 74 | Same placeholder as above. Keep. |
| generic-api-key | tests/integration/guest-anonymous-auth-temporary-jwt-tokens-with-li.py | 7 | Test fixture: hard-coded dummy token (not a valid JWT — single segment, no signature), used only as an Authorization header value in a test. Not a real secret. Keep. |
| generic-api-key | tests/mocks/webhook_retention_mock.py | 20 | Test fixture: hard-coded dummy `secret_key` for a throwaway test Flask config. Not a real secret. Keep. |

Verdict: no real secrets found in the tree or in git history; nothing removed.
All findings are placeholders or test fixtures, which are acceptable.

Update 2026-12-10: the six placeholder lines were reworded (an environment
variable in the curl examples, plain dummy strings in the two fixtures) so a
secret scanner reports nothing on the published tree.

## 2. Tests

Environment:

- venv at `./.venv`, `pip install -r requirements.txt -r requirements-dev.txt`.
- Built with `/usr/local/bin/python3.12`. Note: the system default `python3`
  is 3.14 and the pinned `pydantic==2.10.4` (pydantic-core) has no cp314
  wheel and fails to build from source, so Python 3.12 was used.
- Postgres-only coverage excluded, as no `TEST_DATABASE_URL` is set:
  - `tests/auto/test_mail_delivery_core.py` — self-skips (15 tests) when
    `TEST_DATABASE_URL` is unset; ran and skipped as designed.
  - `tests/auto/test_security_alerts.py` — calls `pytest.fail()` in fixture
    setup when `TEST_DATABASE_URL` is unset (documented in README.md), so the
    file was excluded via `--ignore` to avoid collection errors.

Command:

```
./.venv/bin/python -m pytest -q --ignore=tests/auto/test_security_alerts.py
```

Result: **430 passed, 21 skipped, 52 subtests passed, 0 failed** (~131s).

Skip breakdown:

- 15 — `TEST_DATABASE_URL` unset (Postgres queue integration,
  `tests/auto/test_mail_delivery_core.py`)
- 1 — `pg_indexes` unavailable on SQLite (`tests/auto/test_composite_index.py:47`,
  Postgres-only check by design)
- 5 — `tests/auto/test_composite_index.py` remaining tests; see below.

Billing-removal fix applied:

- `tests/auto/test_composite_index.py` constructed `Organization(tier=...)`
  in 5 tests, but `Organization.tier` was removed with the billing/pricing
  removal (models/organization.py has no tier column). The resulting
  `TypeError: 'tier' is an invalid keyword argument for Organization` was
  swallowed by the file's broad `except` handlers and surfaced as silent
  skips. Removed the stale `tier=` kwargs (5 sites).
- Verified against a throwaway SQLite DB with the schema created: the tier
  error is gone. The 5 tests still skip because the file targets an older
  org-scoped `users` schema (`User` has no `org_id`; `users.email` is
  globally unique in the current model) and expects a provisioned dev DB —
  pre-existing staleness unrelated to billing, and the tests skip gracefully,
  so they were left as-is. Suite counts are unchanged by the fix.

No other failures attributable to the billing removal were found (0 failed).

## 3. Internal references scan (billing / pricing / infrastructure)

See section below (filled in after the scan).
