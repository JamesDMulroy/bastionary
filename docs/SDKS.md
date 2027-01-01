# Access SDKs

Two small clients for the access API (fine-grained checks, relationship
tuples and the authorization model) and for Keep, the app-data API
(storage, sync, search and presence). Neither has any third-party
dependency. The sign-in SDK for web pages is separate, in `sdk/js`.

| Folder | Language | Package |
| --- | --- | --- |
| `sdk/python` | Python 3.9+, standard library only | `bastionary-authz` |
| `sdk/ts` | JavaScript (ES module) with TypeScript types, Node 18+ or a browser | `@bastionary/authz` |

Other languages can use the standard AuthZEN interface at `/api/access/v1`
with any HTTP client; see `docs/AUTHZEN.md`.
The full command list, and the manifest that describes it, is in
`docs/COMMANDS.md`.

## Signing in

Give the client either an API key (sent as `X-API-Key`) or a user's access
token (sent as `Authorization: Bearer`), never both. A key's scope decides
what it may call: `decision-only` for checks, `tuple-writer` for tuples,
`policy-admin` for the model; see `docs/SCOPES-PERMISSIONS.md`.

## Python

```python
from bastionary_authz import BastionaryClient, BastionaryError

bz = BastionaryClient("https://auth.example.com", api_key="bk_...")
if bz.check("user:42", "viewer", "doc:readme")["allowed"]:
    ...
bz.write_tuple("doc", "readme", "editor", "user", "42")
docs = bz.list_objects("user:42", "viewer", "doc")
```

Install from the repository: `pip install ./sdk/python`.

## JavaScript and TypeScript

```js
import { BastionaryClient, BastionaryError } from "@bastionary/authz";

const bz = new BastionaryClient("https://auth.example.com", { apiKey: "bk_..." });
const { allowed } = await bz.check("user:42", "viewer", "doc:readme");
await bz.writeTuple({ objectType: "doc", objectId: "readme", relation: "editor",
                      subjectType: "user", subjectId: "42" });
```

Install from the repository: `npm install ./sdk/ts`.

## Calls

| Python | JavaScript | Route |
| --- | --- | --- |
| `check` | `check` | `POST /api/authz/v1/check` |
| `batch_check` | `batchCheck` | `POST /api/authz/v1/batch-check` |
| `list_objects` | `listObjects` | `POST /api/authz/v1/list-objects` |
| `write_tuple` | `writeTuple` | `POST /api/fga/write` |
| `delete_tuple` | `deleteTuple` | `POST /api/fga/delete` |
| `read_tuples` | `readTuples` | `POST /api/fga/read` |
| `get_model` | `getModel` | `GET /api/fga/model` |
| `put_model` | `putModel` | `PUT /api/fga/model` |
| `validate_model` | `validateModel` | `POST /api/fga/model/validate` |

Every call takes an optional namespace, `default` if left out. Each returns
the `data` part of the server's answer.

## Keep

`KeepClient` calls Keep at `/api/keep/v1`. It signs in the same way as
the access client. Calls use your own space unless you pass
`tenant`, the id of a user who has shared a bucket or app with you.
How tenants, sharing, limits and the realtime protocol work is
explained in [KEEP.md](KEEP.md). The share calls always act on your own
space, whatever `tenant` is set to.

```python
from bastionary_authz import KeepClient

keep = KeepClient("https://auth.example.com", token=access_token)
keep.put_object("photos", "2026/cat.png", png_bytes, content_type="image/png")
data = keep.get_object("photos", "2026/cat.png")
page = keep.list_keys("photos", prefix="2026/")
keep.push("notes", "laptop-1", [{"id": "d1", "entity_id": "n1", "op": "upsert",
                                 "payload": {"text": "hi"}}])
changes = keep.pull("notes", cursor=0)
keep.index("notes", "n1", {"title": "Shopping", "body": "apples"})
hits = keep.search("notes", "apples")["hits"]
keep.share("bucket", "photos", friend_id, "read")  # friend reads with tenant=your id
```

```js
import { KeepClient } from "@bastionary/authz";

const keep = new KeepClient("https://auth.example.com", { token: accessToken });
await keep.putObject("photos", "2026/cat.png", pngBytes, { contentType: "image/png" });
const data = await keep.getObject("photos", "2026/cat.png"); // Uint8Array
const { items, next_cursor } = await keep.listKeys("photos", { prefix: "2026/" });
```

| Python | JavaScript | Endpoint |
| --- | --- | --- |
| `put_object` | `putObject` | `PUT /storage/{bucket}/{key}` (raw bytes) |
| `get_object` | `getObject` | `GET /storage/{bucket}/{key}` (raw bytes) |
| `delete_object` | `deleteObject` | `DELETE /storage/{bucket}/{key}` |
| `list_keys` | `listKeys` | `GET /storage/{bucket}` |
| `usage` | `usage` | `GET /storage` |
| `push` | `push` | `POST /sync/{app}/delta` |
| `pull` | `pull` | `GET /sync/{app}/since` |
| `state` | `state` | `GET /sync/{app}/state` |
| `index` | `index` | `PUT /search/{app}/{doc_id}` |
| `unindex` | `unindex` | `DELETE /search/{app}/{doc_id}` |
| `search` | `search` | `GET /search/{app}` |
| `presence` | `presence` | `GET /realtime/presence` |
| `share` | `share` | `POST /shares` |
| `unshare` | `unshare` | `DELETE /shares` |
| `shares` | `shares` | `GET /shares` |

A key may contain `/` to make folders; no part may be empty, `.` or `..`,
and the client refuses such a name before sending anything. Neither client
follows redirects, so a token is never sent to another address. For live
updates, open a WebSocket to `/api/keep/v1/realtime` and send
`{"action": "auth", "token": ...}` as the first frame.
Keep errors carry the server's code: `BAD_NAME`, `BAD_REQUEST`,
`FORBIDDEN`, `NOT_FOUND`, `TOO_LARGE` or `QUOTA_EXCEEDED`.

## Errors

A failed call raises `BastionaryError` with `status` (the HTTP status),
`code` and `message`. A rejected request body gives the code
`validation_error`, with the field list in `errors`; an answer that is not
JSON gives `bad_response`. If the
server cannot be reached the error has `status` 0 and the code
`network_error`, or `timeout` when the time limit passes; the original
error is kept as its cause. A custom `transport` (Python) or `fetch`
(TypeScript) you pass in replaces the built-in one, including its refusal
to follow redirects, so it must refuse redirects itself. The message
never contains your key or token.
