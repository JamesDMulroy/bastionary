# Commands and the tool manifest

Everything Bastionary does is a named command, such as `USER.ME` or
`EMAIL.LIST_PROVIDERS`. There is one list of them, the registry in
`app/commands/definitions.py`, and every interface uses that same list.

| Interface | How it reaches a command |
| --- | --- |
| Web clients and `sdk/js` | `execute('CODE', params)`, a generated table kept in step by `tests/auto/test_sdk_js_in_step.py` |
| CLI | `bastionary exec CODE` and the named one-shots, all through `Client.execute` |
| Any HTTP client | `POST /api/v1/execute` with `{"command": "CODE", "params": {...}}` |

## The manifest

`GET /api/v1/commands` (signed in) returns the manifest:

```json
{"commands": [{"code": "USER.ME", "description": "Get current authenticated user",
  "auth_required": true, "permissions": [], "category": "USER", "params_schema": null}]}
```

`params_schema` is the command's JSON Schema, or `null` when it takes no
parameters. A tool or agent can turn each entry into a callable tool with
no other source. `bastionary commands [PREFIX]` prints the same list.

## What keeps them in step

`tests/auto/test_command_parity.py` fails when:

- a web client, SDK, the CLI or a script calls a command the registry does
  not have;
- a manifest entry has no description or category, or does not serialise;
- the manifest or execute route is no longer served.
