# Bastionary Code Review — Final Findings

**Date:** 2026-04-02
**Method:** Two-agent debate (proposer + devil's advocate)
**Scope:** Security-focused review of auth, admin, middleware, and API surface

---

## Critical / High — Must Fix Before Production Use

| # | File | Issue | Action |
|---|------|-------|--------|
| 1 | `services/auth.py:260` | Reset token returned in `debug=True` responses | Remove from response; debug flag must not expose tokens |
| 2 | `routers/admin.py:209` | Impersonated JWT has no session entry → can't be revoked | Track impersonation sessions in DB; add revocation endpoint |
| 3 | `config.py` | Default JWT secret / superadmin password — verify SystemExit fires on missing env vars | Add startup assertion test in CI |
| 4 | `routers/admin.py:39` | LIKE injection: `f"%{search}%"` passes `%`/`_` unescaped to ilike() | Escape metacharacters before interpolation or use `func.replace` |
| 5 | `main.py` | `allow_credentials=True` + `allow_methods=['*']` + `allow_headers=['*']` — CORS spec violation | Restrict methods and headers to explicit lists |

## Medium — Fix in Next Sprint

| # | File | Issue | Action |
|---|------|-------|--------|
| 6 | `services/auth.py` | Pre-login/pre-register hook exceptions silently swallowed | Re-raise on blocking hooks |
| 7 | `routers/admin.py` | Audit log not tenant-scoped | Scope to requesting admin's tenant |
| 8 | `main.py` | `/docs` accessible in production | Add `BASTIONARY_DISABLE_DOCS=true` env var check |
| 9 | `middleware/auth.py` | No per-IP rate limit on invalid bearer tokens | Add slowapi rate limit middleware |
| 10 | `services/mfa.py` | TOTP secrets stored recoverable — encrypt at rest | Use Fernet encryption for mfa_secret column |
| 11 | `routers/admin.py` | Admin user list may leak password_hash via ORM object | Explicitly exclude credential fields in Pydantic response model |

## Low / False Alarms

- **`verify_api_key` timing attack**: FALSE ALARM — `hmac.compare_digest` already used in `utils/security.py`
- **`fromisoformat()` ReDoS**: FALSE ALARM — Python stdlib, not regex-based
- **Refresh token race condition**: Overrated — SQLAlchemy transactions mitigate; low practical risk
- **`X-API-Key` content-type spoofing**: Not a real issue as described

## Expiry Check Order (Low)
`services/audit.py:181` checks expiry after hash verification. Move expiry check before `verify_api_key()` call.

---

## Summary

- **3 false alarms** in proposer findings (timing attack on verify_api_key, fromisoformat ReDoS, X-API-Key content-type)
- **5 critical/high** confirmed issues — all fixable
- **6 medium** issues — standard hardening work
- No structural flaws — architecture is sound; issues are implementation-level

**Verdict: Ship-blocker count = 2** (LIKE injection, CORS misconfiguration). The other high items are important but don't represent immediate exploit paths given the superadmin-only access model.
