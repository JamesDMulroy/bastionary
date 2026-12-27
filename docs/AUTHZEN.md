# AuthZEN interface

Bastionary answers access questions in the OpenID AuthZEN 1.0 format, so any
policy enforcement point that speaks AuthZEN can use it as its decision point
without a Bastionary-specific client.

Discovery: `GET /.well-known/authzen-configuration` names the decision point
and the URL of every endpoint below.

## Endpoints

All are `POST`, need a signed-in user or an API key, and answer plain AuthZEN
JSON (no Bastionary envelope). An `X-Request-ID` header of up to 128 letters,
digits and `._:/=+-` is echoed back; any other value is dropped.

| Path                              | Question                                         |
| --------------------------------- | ------------------------------------------------ |
| `/api/access/v1/evaluation`       | May this subject do this action on this resource? |
| `/api/access/v1/evaluations`      | Many of those in one call                        |
| `/api/access/v1/search/subject`   | Which subjects of a type may do it? (admin only) |
| `/api/access/v1/search/resource`  | Which resources of a type may the subject reach? |
| `/api/access/v1/search/action`    | Which actions may the subject do on a resource?  |

An entity `{"type": "doc", "id": "readme"}` is the FGA object `doc:readme`.
The action name is the relation. `subject.properties`, `resource.properties`
and `context` are passed to ABAC conditions as attributes. The authorization
model namespace is the `namespace` query parameter (default `default`).

```json
POST /api/access/v1/evaluation
{"subject": {"type": "user", "id": "42"},
 "action": {"name": "viewer"},
 "resource": {"type": "doc", "id": "readme"}}

{"decision": true}
```

`/evaluations` takes top-level `subject`, `action`, `resource` and `context`
as defaults for each item, and `options.evaluations_semantic`:
`execute_all` (default), `deny_on_first_deny` or `permit_on_first_permit`.
The short-circuit modes stop at the first matching decision.

## Who may ask

A user may ask only about their own subject (`user:<their id>`). Asking about
anyone else needs a global `sys.admin` grant or superadmin; in a batch every
item is checked before any is answered. Subject search is admin-only because
it lists who has access. Decisions from `evaluation` and `evaluations` are
written to the decision log; searches are not, since each can try up to 100
relations.

An API key restricted by scopes needs "Check access" (`decision-only`,
`read-only`, `tuple-writer` or `auditor`); see `SCOPES-PERMISSIONS.md`.

## Limits

A batch holds at most the same number of checks as `/api/authz/v1/batch`;
searches return one page (`"page": {"next_token": ""}`) capped like the FGA
list routes; action search tries at most 100 relations.
