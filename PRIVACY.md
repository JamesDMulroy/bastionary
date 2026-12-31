# Privacy

Effective date: 31 December 2026.

Bastionary collects nothing for the project. It has no telemetry, phone-home
requests, or analytics. Whoever runs an install is the controller of the data in
that install.

## What an install stores

An install stores data in the operator's database and the `/app/data` volume. It
may store:

- accounts and profile fields;
- password hashes;
- MFA factors;
- sessions;
- audit log entries;
- consent records; and
- mail, when Bastionary Mail is used.

## Retention

These are the defaults and setting names in the application code:

| Data | Default | Setting |
|---|---:|---|
| Audit logs | 90 days | No `BASTION_*` setting; `AUDIT_LOG_RETENTION_DAYS` in `app/services/data_retention.py` |
| Revoked or expired sessions | 60 days | No `BASTION_*` setting; `SESSION_RETENTION_DAYS` in `app/services/data_retention.py` |
| FGA decision logging | Enabled | `BASTION_FGA_LOG_DECISIONS` |
| FGA decision log period | 30 days | `BASTION_FGA_DECISION_LOG_DAYS` |

The retention service deletes audit logs older than 90 days and revoked sessions
older than 60 days when its purge runs. The named application code does not show
automatic deletion for the other data listed above; it is kept until the operator
or the user deletes it.

## User rights

The GDPR routes support export at `GET /gdpr/me/export` and deletion at
`DELETE /gdpr/me/data`. With the default API prefix, these are
`/api/v1/gdpr/me/export` and `/api/v1/gdpr/me/data`.

Users can view and change their consent at `GET /consent/me` and
`POST /consent/me`; sending `granted: false` withdraws consent. Consent history is
available at `GET /consent/me/history`.

Users correct their own profile with the `USER.UPDATE` command, sent to
`POST /api/v1/execute`.

## Contact

For data in an install, contact the operator of that install. For the project,
use GitHub private vulnerability reporting:
https://github.com/JamesDMulroy/bastionary/security/advisories/new

## Revision history

| Date | Change |
|---|---|
| 2026-12-31 | Rewritten to list retention, rights and contact. |
