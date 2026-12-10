# Bastionary Incident Response Plan

**Version:** 1.0 | **Effective:** 2026-04-14 | **Owner:** Security Team

---

## 1. Severity Classification

| Level | Definition | SLA |
|-------|-----------|-----|
| P0 — Critical | Active breach, data exfiltration, service fully down | Respond <15 min, resolve <4 hr |
| P1 — High | Suspected breach, auth bypass, partial outage | Respond <1 hr, resolve <24 hr |
| P2 — Medium | Vulnerability confirmed, no exploitation evidence | Respond <4 hr, resolve <7 days |
| P3 — Low | Suspicious activity, minor degradation | Respond <24 hr, resolve <30 days |

---

## 2. Detection Sources

- **Bastionary audit log** — `GET /api/v1/audit` (structured JSON, indexed by command + user + IP)
- **Alert rules engine** — `ALERT.LIST_RULES` / `ALERT.LIST_FIRED`
- **Risk engine** — `RISK.ASSESS` — CRITICAL band events
- **Threat intel** — `SECURITY.BOT_SCORE`, `SECURITY.GEO_VALIDATE`
- **External SIEM** — ship audit logs via `AUDIT.EXPORT` (JSON/CSV) or webhook
- **Uptime monitor** — `HEALTH.DASHBOARD`, `/health` endpoint

---

## 3. Roles and Responsibilities

| Role | Responsibility |
|------|---------------|
| Incident Commander | Declares severity, coordinates response, owns comms |
| Technical Lead | Investigates root cause, implements fixes |
| Security Reviewer | Independent review of scope and impact |
| Communications Lead | Notifies affected customers/users |

---

## 4. Response Playbooks

### P0 — Active Breach

1. **Isolate**: Revoke all sessions via `SESSION.REVOKE_ALL` (no `except_session_id`).
2. **Rotate secrets**: `AUTH.ROTATE_SIGNING_KEY`, rotate all API keys.
3. **Preserve evidence**: Export full audit log before any changes. `AUDIT.EXPORT format=json`.
4. **Assess scope**: Query audit log for the attacker's user_id/IP — what commands ran?
5. **Patch**: Deploy fix. Use `/tmp` deploy pattern to minimize downtime.
6. **Restore**: Re-enable access for verified clean accounts.
7. **Notify**: Affected users within 72 hours (GDPR Article 33/34).
8. **Post-mortem**: Written within 5 business days. Root cause + corrective actions.

### P1 — Suspected Breach

1. Block suspicious user/IP via `SECURITY.GEO_VALIDATE` + risk threshold.
2. Revoke suspected sessions: `SESSION.REVOKE` for affected user_ids.
3. Export audit log for forensics.
4. Review HIBP status: `SECURITY.HIBP_CHECK` for affected emails.
5. Escalate to P0 if exploitation confirmed.

### P2 — Confirmed Vulnerability

1. Assess exploitability — is it exposed in production?
2. If yes: patch immediately, treat as P1.
3. If no: schedule fix within 7 days, document in SECURITY.md.

---

## 5. Evidence Preservation

Before modifying any state during an incident:

```bash
# Export full audit log
curl -X POST /api/v1/execute \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"command":"AUDIT.EXPORT","params":{"format":"json","limit":10000}}' \
  > audit_$(date +%Y%m%d_%H%M%S).json

# Export config audit
curl -X POST /api/v1/execute \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"command":"CONFIG.AUDIT.LIST","params":{"limit":500}}' \
  > config_audit_$(date +%Y%m%d_%H%M%S).json
```

---

## 6. Communication Templates

### Customer Notification (P0/P1)
> Subject: [ACTION REQUIRED] Security Incident Notice — Bastionary
>
> We detected a security incident affecting [SCOPE] on [DATE]. We have [ACTIONS TAKEN].
> Your data [WAS / WAS NOT] accessed. You should [CHANGE PASSWORD / ROTATE API KEYS].
> Contact: security@[your-domain.com]

---

## 7. Post-Incident Checklist

- [ ] Root cause identified and documented
- [ ] Fix deployed and verified
- [ ] Audit log reviewed for full scope
- [ ] Affected users notified (if required)
- [ ] GDPR notification filed if PII was accessed (72hr deadline)
- [ ] Security controls updated to prevent recurrence
- [ ] Post-mortem written and reviewed
- [ ] FEATURES.md and COMPETITOR-SCORECARD.md updated if posture changes
