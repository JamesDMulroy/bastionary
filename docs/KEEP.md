# Keep

Keep is the app-data side of Bastionary. Your users sign in once and your app gets, under the same login and the same permission rules:

- **Storage:** files in named buckets.
- **Sync:** an append-only log of changes, which offline-first apps can push and pull.
- **Search:** simple word search over JSON documents.
- **Realtime:** publish and subscribe channels over one WebSocket.

Every route lives under `/api/keep/v1` and needs a signed-in user (a bearer token or an API key). The SDKs in [SDKS.md](SDKS.md#keep) wrap all of it.

## Whose data: tenants and sharing

Each user has their own space, called a tenant. Its id is the user's id. A call works in your own space unless you add `?tenant=<user id>`. That is how you reach a space someone has shared with you.

The owner of a space can do anything in it. Anyone else needs a share. A share gives one user one right on one thing:

| Right | Allows |
|---|---|
| `read` | Get and list objects, pull sync, search, subscribe to a channel |
| `write` | Everything in `read`, plus put and delete objects, push sync, index documents, publish |
| `admin` | Everything in `write` |

A share can cover one bucket (`kind: "bucket"`), one sync and search app (`kind: "app"`), one realtime channel (`kind: "channel"`), or the whole space (`kind: "all"`).

Owners manage their own shares. A share always lands in the caller's own space: no one can grant access to someone else's data.

```
POST   /api/keep/v1/shares   {"kind": "bucket", "name": "photos", "user_id": "<friend id>", "relation": "read"}
GET    /api/keep/v1/shares   -> {"items": [{"kind", "name", "user_id", "relation"}], "next_cursor"}
DELETE /api/keep/v1/shares?kind=bucket&name=photos&user_id=<friend id>[&relation=read]   -> {"deleted": true}
```

Leave out `relation` to remove every level the user holds.

Writing the same share twice is harmless. Sharing the same thing with the same user again replaces the level: a `write` share followed by a `read` share leaves only `read`. Removing a share takes effect on the next request. Publishing is checked on every message. A subscribed socket loses a channel within 60 seconds of its share being removed: it receives an `error` frame with `FORBIDDEN`, the channel and the tenant.

Every Keep action, allowed or refused, is written to the audit log as `KEEP.<ACTION>`.

## Names and limits

Bucket, app and channel names use 1 to 63 lowercase letters, digits, `-` or `_`, and start with a letter or digit. Object keys may be 1 to 512 characters and may contain `/`. Tenant and user ids use 1 to 36 letters, digits or `-`.

| Limit | Default |
|---|---|
| One object | 25 MiB (`BASTION_KEEP_MAX_OBJECT_BYTES`) |
| Storage per tenant | 1 GiB (`BASTION_KEEP_STORAGE_QUOTA_BYTES`; 0 = no limit). Objects, sync deltas and search documents all count. Each delta costs its payload, its ids and 64 bytes, so deletes count too. |
| Deltas per push | 500 |
| Sync clients per tenant | 256 (a `client_id` stays counted; reuse one per device) |
| One sync page | 4 MiB of stored deltas; page on with the cursor |
| One delta payload | 256 KiB |
| One search document | 64 KiB |
| One realtime message | 64 KiB |
| Channels per socket | 100 |
| Sockets per user | 20 |
| Shares per owner | 1000 |
| Frames a socket sends | 20 a second, bursts of 40 |

Files are kept under `BASTION_KEEP_STORAGE_DIR` (default `data/keep`).

## Storage

```
PUT    /storage/{bucket}/{key}   body = the bytes; Content-Type is kept
GET    /storage/{bucket}/{key}   -> the bytes, with ETag
DELETE /storage/{bucket}/{key}
GET    /storage/{bucket}?prefix=&cursor=&limit=100
                                 -> {"items": [{"key", "size", "content_type", "updated_at"}], "next_cursor"}
GET    /storage                  -> {"buckets", "object_bytes", "sync_bytes", "search_bytes", "used_bytes", "quota_bytes"}  (owner or admin on the whole space)
```

Objects are always served as downloads (`Content-Disposition: attachment`, `Content-Security-Policy: sandbox`, `X-Content-Type-Options: nosniff`), so a stored file can never run as a page on Bastionary's domain.

## Sync

Sync is a log of changes per app. A client pushes the changes it made, then pulls everything after the last cursor it saw.

```
POST /sync/{app}/delta   {"client_id": "phone-1", "deltas": [delta, ...]}
                         -> {"cursor", "accepted", "duplicates", "superseded"}
GET  /sync/{app}/since?cursor=0&limit=100
                         -> {"deltas": [...], "next_cursor"}
GET  /sync/{app}/state[?entity_id=n1][&after=n0&limit=500]
                         -> {"entities": [{"entity_id", "op", "payload", "client_ts", "delta_id"}], "next_after"}
```

A delta looks like this:

```json
{"id": "d1", "entity_id": "n1", "op": "upsert", "payload": {"title": "Shopping"}, "client_ts": "2026-12-27T10:00:00Z"}
```

- `id` is unique per client, up to 128 characters. Pushing the same `id` again counts as a duplicate and changes nothing, so retries are safe.
- `op` is `upsert` (needs a `payload` object) or `delete` (payload `null`).
- `client_ts` must carry a time zone and be no more than one day ahead of the server clock.
- When two changes hit the same entity, the later `client_ts` wins. Ties go to the higher `client_id`, then the higher delta `id`. The losing change stays in the log, marked `superseded`. `state` shows only the winners.
- The log is never compacted: every change, including superseded ones, stays and counts against the storage quota. To reclaim space, delete the objects or search documents you no longer need; sync history has no purge call yet.

## Search

```
PUT    /search/{app}/{doc_id}   body = a JSON object
DELETE /search/{app}/{doc_id}
GET    /search/{app}?q=words&limit=20   -> {"hits": [{"doc_id", "score", "doc"}], "count"}
```

A document matches when it contains every word in `q` (at most 10 words). Results are ranked by how often the words appear. When more than 500 documents match, only the 500 most recently indexed are ranked.

## Realtime

Open a WebSocket to `/api/keep/v1/realtime`. Send your token in the first frame, within 10 seconds. It never goes in the URL.

```json
{"action": "auth", "token": "<access token>"}
```

The server answers `{"type": "ready", "user_id"}`. Then send:

```json
{"action": "subscribe",   "channel": "chat", "tenant": "<optional>"}
{"action": "unsubscribe", "channel": "chat"}
{"action": "publish",     "channel": "chat", "message": {"text": "hi"}}
```

The server replies `{"type": "ok", "action", "channel"}` or `{"type": "error", "error", "message"}`. It sends `{"type": "heartbeat"}` when the line is quiet. Delivered messages look like `{"channel", "tenant", "message", "from"}`.

`GET /realtime/presence` shows how many sockets listen on each channel in your own space.

| Close code | Why |
|---|---|
| 4401 | No valid auth frame |
| 4001 | The session was revoked, the token expired or the user was disabled |
| 4429 | Too many sockets for this user, or frames sent too fast |
| 1013 | The client fell too far behind and was dropped |
| 1009 | A frame was too large |

When a session is revoked in the process that holds its sockets, they close at once. A check every 60 seconds closes the rest: sockets whose session was revoked in another process, and sockets of a disabled user. A socket that cannot keep up (more than 1 MiB or 256 messages waiting) is closed with 1013 rather than slowing the channel.

### Running realtime

Channels and presence live in the memory of one process. Run realtime as a single worker and send only `/api/keep/v1/realtime*` to it, while the rest of the API runs with as many workers as you like. For example:

```
uvicorn main:app --host 127.0.0.1 --port 8401 --workers 1 --ws-max-size 72000
```

and in Caddy, inside the site block and before the main `reverse_proxy`:

```
reverse_proxy /api/keep/v1/realtime* 127.0.0.1:8401
```

With one worker for the whole app no split is needed.

## Errors

Every error is JSON: `{"error": CODE, "message": "..."}`.

| Code | Status | Meaning |
|---|---|---|
| `BAD_NAME` | 400 | A name broke the rules; `field` says which one |
| `BAD_REQUEST` | 400 | The request was malformed |
| `FORBIDDEN` | 403 | No share gives you this right |
| `NOT_FOUND` | 404 | No such object, or no such user to share with |
| `TOO_LARGE` | 413 | Over a size limit |
| `QUOTA_EXCEEDED` | 429 | The tenant's storage is full |
