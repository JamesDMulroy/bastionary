# Selling and delivering updates

Bastionary is a free, MIT-licensed, self-hosted identity and licensing server. This guide is for operators who already issue licences and now need to manage roles, publish updates, or sell through their own payment account.

Every command below uses the same endpoint:

```http
POST /api/v1/execute
Content-Type: application/json
```

The body has a command code and a parameter object, for example:

```json
{"command":"UPDATE.CHECK","params":{"app_identifier":"com.example.editor","current_version":"2.2.0","platform":"windows"}}
```

See [Licensing](licensing.md) for issuing and validating licences. Revoke a licence with `LICENSE.REVOKE` (needs `license.manage`). See the [Feature reference](feature-reference.md) for the wider command surface.

## Roles and who may do what

Roles bundle permission codes. A caller cannot grant or assign a permission they do not already hold. Role and permission changes are scoped to the caller's team where `team_id` is supplied. The command service also limits a user to their own effective-permission view unless they are a superadmin.

The role commands are:

| Command | Parameters |
|---|---|
| `ROLE.CREATE` | `name`, optional `description`, optional `team_id`, `permission_codes` (list) |
| `ROLE.GET` | `role_id` |
| `ROLE.UPDATE` | `role_id`, optional `name`, `description`, `permission_codes` |
| `ROLE.DELETE` | `role_id` |
| `ROLE.LIST` | optional `team_id`, `page`, `per_page` |

The permission commands are:

| Command | Parameters |
|---|---|
| `PERM.ASSIGN_ROLE` | `user_id`, `role_id`, optional `team_id` |
| `PERM.REMOVE_ROLE` | `user_id`, `role_id`, optional `team_id` |
| `PERM.CHECK` | `user_id`, `permission_code`, optional `team_id` |
| `PERM.LIST` | optional `category`, `app_id`, `page`, `per_page` |
| `PERM.USER_PERMS` | `user_id`, optional `team_id` |

Creating or changing a role requires `role.manage`; assigning or removing a role requires `perm.manage`. For example, create a support role with `license.manage`, then assign it:

```json
{"command":"ROLE.CREATE","params":{"name":"support","permission_codes":["license.manage"]}}
```

## Delivering updates

Publish a version with `UPDATE.PUBLISH`. It requires `product.manage` and accepts `app_id`, `version`, `platform` (default `windows`), `download_url` (default empty string), optional `changelog`, `release_notes`, `file_size`, `sha256`, `is_prerelease` (default `false`), and `rollout_percentage` (default `100`).

```json
{"command":"UPDATE.PUBLISH","params":{"app_id":"app-123","version":"2.3.0","platform":"windows","download_url":"https://downloads.example/app-2.3.0.exe","changelog":"Faster export","rollout_percentage":25}}
```

Raise the rollout later with `UPDATE.SET_ROLLOUT`, using `version_id` and `percentage`. To return to an earlier state, use `UPDATE.ROLLBACK` with `version_id`. Both commands require `product.manage`.

Clients can check without signing in:

```json
{"command":"UPDATE.CHECK","params":{"app_identifier":"com.example.editor","current_version":"2.2.0","platform":"windows","user_id":"stable-user-id"}}
```

`UPDATE.CHECK` uses `app_identifier`, `current_version`, optional `platform` (default `windows`), and optional `user_id`. A stable user id keeps staged rollout assignment consistent. A client that has the current version gets no update.

For a licensed download, call `DOWNLOAD.GET_URL` with `product_id`, `platform`, and `entitlement_token`. It returns a short-lived download URL. Example:

```json
{"command":"DOWNLOAD.GET_URL","params":{"product_id":"my-editor","platform":"windows","entitlement_token":"ent_..."}}
```

## Selling through your own payment provider

Bastionary sells nothing itself. Its hosted admin pages have no payment screens. Selling is done through the API or the `bastionary payment ...` CLI commands, using your own provider account. Prices are configured per provider in `BASTION_PAYMENT_PROVIDERS`; Bastionary does not store prices or card data. Read [Payment providers](../docs/PAYMENTS.md) for provider setup, credentials, and webhook URLs.

All `PAYMENT.*` commands need a signed-in user.

`PAYMENT.PROVIDERS` takes no parameters and reports the providers available on this server. Start a hosted checkout with `PAYMENT.CHECKOUT` using `provider`, `app_slug`, `success_url`, `cancel_url`, and optional `tier` (default `standard`):

```json
{"command":"PAYMENT.CHECKOUT","params":{"provider":"stripe","app_slug":"my-editor","success_url":"https://my-editor.example/paid","cancel_url":"https://my-editor.example/","tier":"standard"}}
```

The provider webhook creates a licence after a purchase or new subscription. A refund or cancelled subscription revokes the matching licence after the provider confirms the event. Renewals leave an active licence in place. The same webhook event is safe to deliver twice.

`success_url` and `cancel_url` must use https and sit on one of the app's redirect URLs or on the server's own app URL. `PAYMENT.PORTAL`'s `return_url` follows the same rule.

For an existing licence, `PAYMENT.PORTAL` takes `license_id` and `return_url`; `PAYMENT.REFUND` and `PAYMENT.CANCEL` each take `license_id`. A customer may access or cancel only their own licence. Refunds require `license.manage`. Use `PAYMENT.REFUND` or `PAYMENT.CANCEL` only when you want the provider action that leads to licence revocation.

## FAQ

### Do my app users need Bastionary accounts?

No. Your application can use a licence key for its licence operations. Operators sign in to manage products, licences, roles, and payments.

### Does Bastionary receive card data?

No. Your payment provider handles card data. Bastionary receives verified provider events and stores the resulting licence relationship.

### Can one licence move to another customer?

Yes. Use `LICENSE.TRANSFER` with `license_id` and `to_user_id`. The caller must own the licence and it must be active. Ownership changes and all existing machine activations are cleared.

### Does an update check require login?

No. `UPDATE.CHECK` is registered as an unauthenticated command. Publish, rollout, and rollback operations require the product-management permission.

### What if the server is unavailable when an app starts?

Design the client for an offline grace window, or issue an offline licence that the client can verify locally. The exact licence choices and commands are in [Licensing](licensing.md).
