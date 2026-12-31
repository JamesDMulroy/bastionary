# lib

Shared TypeScript modules for the Bastionary Mail web app. Each folder holds one concern; tests sit beside the code as `*.test.ts`.

| Path | What it holds |
| --- | --- |
| `ai/` | Local, on-device assistance helpers |
| `audit/` | Client-side audit log entries |
| `auth/` | Session handling for the browser and the server, safe redirect paths, revoked-token checks |
| `config/` | Content Security Policy and site settings |
| `crypto/` | OpenPGP encryption and signing |
| `jmap/` | JMAP client, mail actions, server-side mailbox moves |
| `mail/` | Attachments, message bodies, calendar invites, forwarding, identities, app passwords |
| `privacy/` | Privacy posture and per-tenant overrides |
| `standards/` | JMAP protocol constants |
| `theme/` | Theme provider |
| `api-version.ts` | API version check |
| `jmap-download.ts` | Attachment downloads served from the app's own origin |
| `jmap-rate-limit.ts`, `rate-limit.ts` | Per-method and general rate limits |
| `request-size-limit.ts` | Request body size limit |
| `logger.ts` | Logging |

Add a module as a new file or folder here, import it by path (`@/lib/...`), and put its test beside it.
