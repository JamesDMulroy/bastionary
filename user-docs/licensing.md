# Licensing in your app

Bastionary helps your app decide whether a user may run it, which tier they have,
and which features that tier unlocks. It is free, MIT-licensed, and self-hosted.
Your app can check online at startup or verify a signed licence file without a
network connection.

## One request shape

Every command uses the same endpoint and envelope:

```http
POST /api/v1/execute
Authorization: Bearer <TOKEN>
Content-Type: application/json
```

```json
{"command":"LICENSE.VALIDATE","params":{"key":"<LICENSE_KEY>"}}
```

`LICENSE.VALIDATE`, `LICENSE.ACTIVATE` and `LICENSE.VERIFY_OFFLINE` need no token.
Do not ship a token in your customer app. The other commands on this page need a
token.

For example, a command call with curl looks like this:

```bash
curl -X POST https://licenses.example.com/api/v1/execute \
  -H 'Authorization: Bearer <TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{"command":"APP.REGISTER","params":{"name":"Sketch Desk","slug":"sketch-desk"}}'
```

The browser SDK in `sdk/js` exposes the same operation:

```js
const bastion = new BastionClient('https://licenses.example.com');
const reply = await bastion.execute('LICENSE.VALIDATE', {
  key: licenseKey,
  machine_fingerprint: machineFingerprint
});
```

There is no Python licensing client. Use plain HTTP, or copy the browser client
from `sdk/js` into your web app.

## First setup

### 1. Register your app

Run `APP.REGISTER` once as an administrator. Its parameters are `name`, optional
`slug`, optional `description`, and optional `redirect_urls`.

```bash
curl -X POST https://licenses.example.com/api/v1/execute \
  -H 'Authorization: Bearer <TOKEN>' -H 'Content-Type: application/json' \
  -d '{"command":"APP.REGISTER","params":{"name":"Sketch Desk","slug":"sketch-desk","description":"A desktop drawing app"}}'
```

Keep the returned app identity and use its slug when creating licences.

### 2. Create a licence

Run `LICENSE.CREATE` with `app_slug`. You may also pass `user_id`, `tier`,
`license_type`, `max_activations`, `expires_at`, and `metadata`.

```bash
curl -X POST https://licenses.example.com/api/v1/execute \
  -H 'Authorization: Bearer <TOKEN>' -H 'Content-Type: application/json' \
  -d '{"command":"LICENSE.CREATE","params":{"app_slug":"sketch-desk","tier":"pro","max_activations":2}}'
```

Store the returned `key` securely. Do not put an administrator token in the
customer app.

## The two-call integration

Use two calls in the customer app: activate the machine once, then validate on
each startup.

First, call `LICENSE.ACTIVATE` with the licence `key` and a stable,
non-reversible `machine_fingerprint` that your app computes:

```json
{"command":"LICENSE.ACTIVATE","params":{"key":"SF-7K2P-9QXR","machine_fingerprint":"machine-hash"}}
```

Activation binds that machine to the licence. Repeating it for the same machine
is safe. If the activation limit is reached, ask the user to release another
machine before trying again.

At every startup, call `LICENSE.VALIDATE` with the same two parameters:

```json
{"command":"LICENSE.VALIDATE","params":{"key":"SF-7K2P-9QXR","machine_fingerprint":"machine-hash"}}
```

If the response says the licence is valid, start the app. Use its tier and
activation counts to show the account state. An expired licence returns
`valid: false` with an error. If it is not valid, show a useful
reason and a path to renew, reactivate, or contact support. If the server is
temporarily unreachable, cache the last successful result only for a grace
period that your product deliberately chooses.

## Trials

Trials are authenticated commands. Create one with `TRIAL.CREATE` using
`app_slug`; optional parameters are `user_id`, `tier`, and `days`.

```json
{"command":"TRIAL.CREATE","params":{"app_slug":"sketch-desk","tier":"trial","days":14}}
```

Use `TRIAL.STATUS` with `app_slug` and optional `user_id` to show remaining time:

```json
{"command":"TRIAL.STATUS","params":{"app_slug":"sketch-desk"}}
```

An administrator can extend a trial with `TRIAL.EXTEND`. It takes `license_id`
and `days`:

```json
{"command":"TRIAL.EXTEND","params":{"license_id":"lic_123","days":7}}
```

The CLI has the same operations:

```bash
bastionary trial start sketch-desk --tier trial --days 14
bastionary trial status sketch-desk
bastionary trial extend lic_123 --days 7
```

Add `--user USER_ID` to `trial start` or `trial status` when an administrator is
working for another user.

## Feature entitlements

Entitlements are feature decisions for a product and tier. Set a tier rule with
`ENTITLEMENT.SET`. Its parameters are `product_id`, `feature_key`, `tier`, and
optional `enabled`, `limit_value`, and `description`.

```json
{"command":"ENTITLEMENT.SET","params":{"product_id":"prod_123","feature_key":"export_pdf","tier":"pro","enabled":true,"limit_value":100}}
```

Check a user's rule with `ENTITLEMENT.CHECK`. The exact parameters are
`product_id`, `feature_key`, and optional `user_id`:

```json
{"command":"ENTITLEMENT.CHECK","params":{"product_id":"prod_123","feature_key":"export_pdf","user_id":"user_123"}}
```

For a customer-specific exception, use `ENTITLEMENT.OVERRIDE` with `user_id`,
`feature_key`, and optional `enabled`, `limit_value`, and `reason`:

```json
{"command":"ENTITLEMENT.OVERRIDE","params":{"user_id":"user_123","feature_key":"export_pdf","enabled":true,"limit_value":250,"reason":"Support grant"}}
```

An override is the user-specific decision. Otherwise use the tier rule. Treat a
missing or disabled result as unavailable, and enforce numeric limits in your
app as well as displaying them.

`ENTITLEMENT.SET` and `ENTITLEMENT.OVERRIDE` require the `product.manage`
permission. `ENTITLEMENT.CHECK` for another user's `user_id` requires a
superadmin.

## Offline licences

Offline licensing is for air-gapped installs and machines that cannot call the
server at launch. The operator activates a machine and sends the resulting
signed licence file to the customer.

Call `LICENSE.ACTIVATE_OFFLINE` with `key`, `machine_fingerprint`, and optional
`grace_days`. Save the returned signed file as a `.lic` file:

```json
{"command":"LICENSE.ACTIVATE_OFFLINE","params":{"key":"SF-7K2P-9QXR","machine_fingerprint":"machine-hash","grace_days":7}}
```

Your app keeps the signed file beside its own data and verifies it locally at
launch. For a connected operator check, send its text as `content` to
`LICENSE.VERIFY_OFFLINE`; optionally include `machine_fingerprint`:

```json
{"command":"LICENSE.VERIFY_OFFLINE","params":{"content":"<SIGNED_LICENCE_FILE>","machine_fingerprint":"machine-hash"}}
```

To release the seat, call `LICENSE.DEACTIVATE_OFFLINE` with `key` and
`machine_fingerprint`:

```json
{"command":"LICENSE.DEACTIVATE_OFFLINE","params":{"key":"SF-7K2P-9QXR","machine_fingerprint":"machine-hash"}}
```

The offline CLI mirrors the file flow:

```bash
bastionary offline activate SF-7K2P-9QXR machine-hash --grace-days 7 --out app.lic
bastionary offline verify app.lic --fingerprint machine-hash
bastionary offline deactivate SF-7K2P-9QXR machine-hash
```

A signed file can continue through its configured grace period after expiry.
Offline verification cannot learn about a revocation immediately, so use short
lifetimes and issue replacement files when appropriate.

For a self-hosted deployment, settings use the `BASTION_` prefix followed by a
field in `app/config.py`. Relevant licensing fields include
`BASTION_LICENSE_KEY_PREFIX` and `BASTION_OFFLINE_GRACE_DAYS`.

## Where to go next

See the [Feature reference](feature-reference.md) for the complete command and
response reference, and [Payment providers](../docs/PAYMENTS.md) for connecting
licence sales to a payment service.
