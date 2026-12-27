# API-key scopes

An API key acts for the user who made it. Scopes can narrow what the key may
do. They never widen it: the owner's own permissions still apply on top, and
there is no admin bypass (a superadmin who makes a `decision-only` key gets a
`decision-only` key).

## Unrestricted keys

A key with no scopes, or with only the older names `read`, `write`, `billing`,
`admin`, `webhooks`, `licenses` and `teams`, keeps its owner's full access.
Keys made before scopes existed keep working unchanged.

## Restricted keys

A key that carries at least one of the scopes below is restricted. It reaches
only the authorization routes and FGA commands that one of its scopes allows.
Every other route and command answers `403` (REST) or `FORBIDDEN` (command
API), so a decision-only key cannot read users, make keys or change settings.

| Scope           | Check access | Read tuples | Write tuples | Read model | Write model | Read decision log |
| --------------- | :----------: | :---------: | :----------: | :--------: | :---------: | :---------------: |
| `decision-only` | yes          |             |              |            |             |                   |
| `read-only`     | yes          | yes         |              | yes        |             | yes               |
| `tuple-writer`  | yes          | yes         | yes          |            |             |                   |
| `policy-admin`  |              |             |              | yes        | yes         |                   |
| `auditor`       | yes          |             |              |            |             | yes               |

"Read model" includes the review routes `POST /api/fga/model/validate`,
`/analyze` and `/diff`, which store nothing. `POST /api/fga/model/impact`
lists which users would gain or lose access, so it needs "Read tuples".

The AuthZEN routes under `/api/access/v1` count as "Check access".

Combine scopes to combine what they allow: `tuple-writer` plus `policy-admin`
can manage both tuples and the model.

The decision log (`GET /api/fga/decisions` and `/api/fga/decisions/export`,
command `FGA.DECISIONS`) is also admin-only: a log reader's key must belong to
an administrator.

## Rules for making a key

- At most 16 scopes per key; repeated names are dropped.
- An unknown scope name is refused with `VALIDATION_ERROR`.
- The mapping of each route and command to what it needs lives in
  `app/services/api_key_scopes.py`. A route or command that is not listed is
  refused for a restricted key.
