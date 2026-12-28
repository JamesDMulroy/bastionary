# OIDC clients

Bastionary is an OpenID Connect provider. Apps that sign people in through it
are registered as clients. Discovery is at
`<issuer>/.well-known/openid-configuration` (also served at
`<issuer>/api/oidc/.well-known/openid-configuration`).

There are two kinds of client.

| Kind | Use it for | How it proves who it is |
|---|---|---|
| Confidential | A server-side app, such as a web app's backend | Its client secret (Basic header or `client_secret` in the body) |
| Public | An app that cannot keep a secret: a phone app, a desktop app, a single-page app | No secret. It must use PKCE with `S256` |

## Register a client

A superadmin registers clients with `POST /api/oidc/register`:

```json
{
  "client_name": "Mail web",
  "redirect_uris": ["https://mail.example.com/api/auth/callback"],
  "scopes": "openid email profile offline_access",
  "require_consent": true
}
```

The answer holds `client_id` and `client_secret`. The secret is shown only
once; store it straight away.

For a public client, add `"token_endpoint_auth_method": "none"`:

```json
{
  "client_name": "Mail phone app",
  "redirect_uris": ["com.example.mail:/callback"],
  "scopes": "openid email profile offline_access",
  "token_endpoint_auth_method": "none"
}
```

The answer has no secret.

## What a public client must do

- Send `code_challenge` and `code_challenge_method=S256` to `/api/oidc/authorize`.
  Without them the request is refused.
- Send `code_verifier` and `client_id`, and no secret, to `/api/oidc/token`.
- Refresh with `grant_type=refresh_token` and `client_id`, again with no
  secret. Each refresh token works once; using an old one revokes the whole
  family.
- It cannot use `client_credentials` or token exchange (RFC 8693), and it
  cannot call introspection. Those need a confidential client.

## Rotating a confidential client's secret

`POST /api/oidc/clients/{client_id}/rotate-secret?grace_hours=24` returns a new
secret. The old one keeps working until the grace period ends (1 to 168 hours),
so you can roll the new secret out without downtime. Public clients have no
secret to rotate.
