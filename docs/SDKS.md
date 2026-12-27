# Access SDKs

Two small clients for the access API: fine-grained checks, relationship
tuples and the authorization model. Neither has any third-party
dependency. The sign-in SDK for web pages is separate, in `sdk/js`.

| Folder | Language | Package |
| --- | --- | --- |
| `sdk/python` | Python 3.9+, standard library only | `bastionary-authz` |
| `sdk/ts` | JavaScript (ES module) with TypeScript types, Node 18+ or a browser | `@bastionary/authz` |

Other languages can use the standard AuthZEN interface at `/api/access/v1`
with any HTTP client; see `docs/AUTHZEN.md`.

## Signing in

Give the client either an API key (sent as `X-API-Key`) or a user's access
token (sent as `Authorization: Bearer`), never both. A key's scope decides
what it may call: `decision-only` for checks, `tuple-writer` for tuples,
`policy-admin` for the model; see `docs/SCOPES-PERMISSIONS.md`.

## Python

```python
from bastionary_authz import BastionaryClient, BastionaryError

bz = BastionaryClient("https://app.bastionary.com", api_key="bk_...")
if bz.check("user:42", "viewer", "doc:readme")["allowed"]:
    ...
bz.write_tuple("doc", "readme", "editor", "user", "42")
docs = bz.list_objects("user:42", "viewer", "doc")
```

Install from the repository: `pip install ./sdk/python`.

## JavaScript and TypeScript

```js
import { BastionaryClient, BastionaryError } from "@bastionary/authz";

const bz = new BastionaryClient("https://app.bastionary.com", { apiKey: "bk_..." });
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

## Errors

A failed call raises `BastionaryError` with `status` (the HTTP status),
`code` and `message`. A rejected request body gives the code
`validation_error`, with the field list in `errors`; an answer that is not
JSON gives `bad_response`. The message never contains your key or token.
