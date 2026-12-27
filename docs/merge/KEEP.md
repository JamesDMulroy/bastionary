# Keep inside Bastionary: design

Keep was a separate service for app data: file storage, sync, realtime
messages and search. It reached Bastionary over HTTP for sign-in, access
checks, licences and audit. Inside Bastionary those calls become plain
function calls, and Keep's own sign-in, rate limiting and HTTP client go away.

All Keep routes live under `/api/keep/v1` and need a signed-in user
(`Authorization: Bearer <access token>`, or an API key).

## Tenancy

- A **tenant** is the signed-in user: `tenant_id = user.id`. Every row and
  every stored file carries it, and every query filters on it.
- A user can open another tenant's bucket only through a sharing rule in the
  access engine: `fga_service.check(namespace="keep:<tenant_id>",
  object_type="keep_bucket", object_id=<bucket>, relation=<read|write|admin>,
  subject_type="user", subject_id=<user id>)`. The tenant is in the namespace,
  so two tenants never share rules.
- Sync and search data is shared per app the same way, with object id
  `app:<app>`. A colon cannot appear in a bucket name, so sharing a bucket
  never opens an app of the same name. Realtime channels use `channel:<name>`
  the same way.
- Routes take an optional `?tenant=<id>` to act on a shared tenant; without it
  the caller's own tenant is used and the owner always has every right.

## Names and limits

- Bucket: `^[a-z0-9][a-z0-9_-]{0,62}$`. App name and channel: the same rule.
- Key: 1 to 512 characters, no leading `/`, no `\`, no empty, `.` or `..`
  segment, no control characters.
- One object is at most `keep_max_object_bytes` (default 25 MiB); the body is
  read in chunks and refused past the limit with 413.
- Each tenant may store `keep_storage_quota_bytes` in total (default 1 GiB,
  0 means no limit). A write that would pass it is refused with 429
  `QUOTA_EXCEEDED` before anything is written. Usage is the sum of
  `size_bytes` in the tenant's rows, counted in the same transaction.

## Storage

- Table `keep_objects`: id, tenant_id, bucket, key, size_bytes, content_type,
  sha256, created_by, created_at, updated_at; unique (tenant_id, bucket, key).
- Backend interface `put/get/delete` by an opaque storage path. The default
  backend writes files under `keep_storage_dir` (default `data/keep`), at
  `<tenant>/<sha256 of bucket+key>`, so no user text reaches the filesystem.
  Writes go to a temporary file and are renamed into place.
- Routes:
  - `PUT /storage/{bucket}/{key:path}` raw body: `{ok,bucket,key,size}`.
  - `GET /storage/{bucket}/{key:path}`: the bytes, 404 if missing.
  - `DELETE /storage/{bucket}/{key:path}`: `{ok}`; 404 if missing.
  - `GET /storage/{bucket}?prefix=&limit=1..1000&cursor=`:
    `{items:[{key,size,content_type,updated_at}],next_cursor}`.
  - `GET /storage`: the tenant's buckets with object count and bytes, and
    the quota.
- No presigned links: every read goes through sign-in, access check and audit.
- Lifecycle rules are not carried (no user used them).

## Sync

- Tables `keep_sync_deltas` (integer id, tenant_id, app_name, entity_id, op
  `upsert|delete`, payload JSON, client_id, client_delta_id, client_ts,
  server_ts, superseded) and `keep_sync_cursors` (tenant, app, client_id,
  cursor).
- `POST /sync/{app}/delta` `{client_id, deltas:[{id, entity_id, op, payload,
  client_ts}]}`, at most 500 deltas and 256 KiB of payload each.
  - `id` is the client's idempotency key: unique per (tenant, app, client_id);
    a retried delta is skipped and reported as `duplicate`.
  - Last writer wins by `client_ts` (timezone-aware ISO 8601, refused with 400
    otherwise), ties broken by client_id then id. A delta older than the
    current winner for its entity is stored with `superseded=true`.
  - Returns `{cursor, accepted, duplicates, superseded}`.
- `GET /sync/{app}/since?cursor=&limit=1..1000`: deltas with id greater than
  the cursor, in id order; `next_cursor` is the last id. The cursor is a plain
  integer, so it never skips a row.
- `GET /sync/{app}/state?entity_id=`: the current winner of each entity.

## Search

- Table `keep_search_docs` (tenant_id, app_name, doc_id, body JSON, text,
  updated_at; primary key tenant+app+doc_id).
- `PUT /search/{app}/{doc_id}`, `DELETE /search/{app}/{doc_id}`,
  `GET /search/{app}?q=&limit=1..100` returns `{hits:[{doc_id,score,doc}]}`.
- The query is split into words; a document matches when its text holds every
  word (case-folded), ranked by how often the words occur. It runs in the
  database, so it works on SQLite and PostgreSQL alike. A separate search
  engine is not needed and not carried.

## Realtime

- WebSocket `/api/keep/v1/realtime`. The first frame must be
  `{"action":"auth","token":"<access token>"}` within 10 seconds; the token is
  checked exactly like a bearer token, including its session. The token is
  never put in the URL.
- Frames: `subscribe`, `unsubscribe`, `publish` with a channel; publish needs
  write rights on the tenant, and a message is at most 64 KiB. Channels are
  scoped to the tenant. Delivery is `{channel, message, from}`; a slow socket
  is dropped rather than stalling others.
- The session revocation hub moves to `services/revocation_hub.py`; realtime
  listens to it in-process and closes the sockets of a revoked session with
  code 4001. The old HTTP revocation stream and the other Keep-only HTTP
  endpoints are removed.
- `GET /realtime/presence`: the caller's tenant only.

## Audit

Every write (put, delete, sync push, search index or delete, publish) and
every refusal by the access check is written with `services.audit.log_command`
as `KEEP.<ACTION>`, with tenant, bucket or app and size, never file bodies.

## Not carried

- The raw SQL proxy: it ran tenant SQL on an administrator connection and
  could not be made safe. Apps store data through sync and storage instead.
- Keep's own sign-in, rate limiter, metrics port, SIEM forwarder, presigned
  links, lifecycle rules, backup mirror and tenant creation call.
- The old Keep SDKs. New small clients for TypeScript and Python live under
  `sdk/`.

## Pieces (test first, one or two files each)

1. Models and migration (`models/keep.py`, revision `a912fa0a2026`).
2. Names and limits helpers (`services/keep_names.py`).
3. Storage backend and service (`services/keep_storage.py`).
4. Storage routes (`routers/keep_storage.py`).
5. Sync service (`services/keep_sync.py`).
6. Sync routes (`routers/keep_sync.py`).
7. Search service and routes (`services/keep_search.py`, `routers/keep_search.py`).
8. Revocation hub move and realtime (`services/revocation_hub.py`,
   `routers/keep_realtime.py`).
9. Mount, settings, retire the old Keep endpoints (`main.py`, `config.py`).
10. SDK clients and user docs.
