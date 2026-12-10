# CORS.md

## Allowed Origins

To enable CORS, you must specify the origins from which the API is allowed to receive requests. The origins can be specified by a single URL or by a glob pattern (more on this later).

### Single Origin

You can specify a single origin by using the `allowed_origins` field.

```yaml
api prophets:
  cors:
    enabled: true
    allowed_origins: "https://example.com"

### Glob Pattern

You can specify a glob pattern by using the `allowed_origins` field with a glob pattern.

```yaml
api prophets:
  cors:
    enabled: true
    allowed_origins: "https://*.example.com"

### Wildcard

You can also specify a wildcard to match any origin.

```yaml
api prophets:
  cors:
    enabled: true
    allowed_origins: "*"

## Pref Flight Cache

You can enable the preflight cache by setting `preflight_cache` to true.

```yaml
api prophets:
  cors:
    enabled: true
    preflight_cache: true

## Credentials Handling

You can specify the handling of credentials by setting `credentials_handling` to a value of `send_credentials` or `no_credentials`.

```yaml
api prophets:
  cors:
    enabled: true
    credentials_handling: send_credentials

## Dev-Mode Wildcards

When running in dev mode, the `allowed_origins` field supports wildcards by default.

```yaml
api prophets:
  cors:
    enabled: true
    allowed_origins: "*"

Note: In dev mode, the `allowed_origins` field will automatically allow requests from any origin. This is to make it easier to test your API during development. However, be sure to remove this when moving to production.
