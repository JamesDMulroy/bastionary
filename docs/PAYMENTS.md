# Payment providers (optional)

Bastionary is free and open source and sells nothing itself. If you sell your own
software, Bastionary can take the payment through your own account with a payment
provider and issue the customer a licence when it clears. Nothing here is on until you
configure a provider; an unconfigured provider answers 404 at its webhook and
`VALIDATION_ERROR` to every command.

Bastionary never sees card data and never stores prices. Each provider's price lives in
your account with that provider; Bastionary only names which price to charge.

For the older single-provider Stripe sales flow (guest checkout, `/thanks`, launch
offers), see `LICENCE-SALES.md`. The two can run side by side.

## Providers

| Provider | Checkout | Customer portal | Refund | Subscriptions |
|---|---|---|---|---|
| Stripe | yes | yes | yes | yes |
| Paddle | yes | yes | yes | yes |
| PayPal | yes | no | yes | no |
| Lemon Squeezy | yes | yes | no | yes |
| Coinbase Commerce | yes | no | no | no |

`PAYMENT.PROVIDERS` returns this table for your server, with `available: true` only for
the providers whose settings are complete.

## Configuration

All provider settings go in one JSON value, `BASTION_PAYMENT_PROVIDERS`, set in the
environment (never in git). Each key is a provider name; `products` maps an app's slug to
that provider's price for it.

```json
{
  "stripe": {
    "secret_key": "sk_live_...",
    "webhook_secret": "whsec_...",
    "products": {"myapp": {"price_id": "price_...", "recurring": false}}
  },
  "paddle": {
    "api_key": "...", "webhook_secret": "...", "sandbox": false,
    "products": {"myapp": {"price_id": "pri_...", "recurring": true}}
  },
  "paypal": {
    "client_id": "...", "client_secret": "...", "webhook_id": "...", "sandbox": false,
    "products": {"myapp": {"currency": "USD", "amount": "49.00", "name": "My App"}}
  },
  "lemonsqueezy": {
    "api_key": "...", "webhook_secret": "...", "store_id": "12345",
    "products": {"myapp": {"variant_id": "67890", "recurring": false}}
  },
  "coinbase": {
    "api_key": "...", "webhook_secret": "...",
    "products": {"myapp": {"currency": "USD", "amount": "49.00", "name": "My App"}}
  }
}
```

A provider is available only when every credential it needs is set:

| Provider | Required keys |
|---|---|
| Stripe | `secret_key`, `webhook_secret` (falls back to `BASTION_STRIPE_SECRET_KEY` for the key) |
| Paddle | `api_key`, `webhook_secret` |
| PayPal | `client_id`, `client_secret`, `webhook_id` |
| Lemon Squeezy | `api_key`, `webhook_secret`, `store_id` |
| Coinbase Commerce | `api_key`, `webhook_secret` |

`sandbox: true` points Paddle and PayPal at their test APIs.

Each entry under `products` sells one tier. The app's slug (`myapp`) is the
`standard` tier; any other tier needs its own entry, named `<slug>:<tier>`, with
its own price, for example `"myapp:pro": {"price_id": "price_..."}`. A checkout
for a tier with no entry of its own is refused, so a buyer cannot pay the
standard price for a higher tier.

## Webhooks

Point each provider's webhook at:

```
https://<your-server>/api/payments/webhook/<provider>
```

where `<provider>` is `stripe`, `paddle`, `paypal`, `lemonsqueezy` or `coinbase`. Every
request is verified with that provider's signature scheme (PayPal's through its own
verification API) before anything changes. Bodies over 256 KB are refused with 413, a bad
signature with 400.

What an event does:

- **Purchase or new subscription:** creates a licence for the buyer on the app they paid for.
- **Refund or cancelled subscription:** revokes that licence.
- **Renewal:** nothing; the licence stays active.

The same event delivered twice changes nothing the second time.

A purchase event only creates a licence for what Bastionary itself offered at checkout.
Lemon Squeezy returns the checkout's custom data in its webhooks, but a buyer can also set
custom data on a shareable checkout link, so Bastionary signs the fields it sets (owner,
app, tenant, tier, purchase type and variant) with the webhook secret. An event whose
custom data is unsigned or changed, or that paid for a different variant than the one
signed, is ignored.

Paddle works the same way: the custom data carries a signature over the fields Bastionary
set and the price, and a transaction or subscription for any other price grants nothing.

PayPal's custom field is too short for a signature, and anyone holding the public client
id can create an order on the merchant account. So each PayPal order Bastionary creates
carries, in its invoice id, a tag sealed with the client secret over the order's custom
id and amount. Bastionary captures and licenses only orders whose tag verifies. Rotating
the PayPal client secret voids orders still awaiting payment; buyers simply check out again.

## Commands

All need a signed-in user. Return links must be `https` and on one of the app's own
redirect addresses or this server's `BASTION_APP_URL`.

| Command | Parameters | Returns |
|---|---|---|
| `PAYMENT.PROVIDERS` | none | `{providers: [...]}` |
| `PAYMENT.CHECKOUT` | `provider`, `app_slug`, `success_url`, `cancel_url`, `tier` (default `standard`) | `{checkout_url, session_id, provider}` |
| `PAYMENT.PORTAL` | `license_id`, `return_url` | `{portal_url, provider}` |
| `PAYMENT.REFUND` | `license_id` (needs `license.manage`) | `{refund_requested, license_id, provider}` |
| `PAYMENT.CANCEL` | `license_id` | `{cancel_requested, license_id, provider}` |

A user can open the portal for, or cancel, only their own licences; refunds are for
administrators. `license.manage` covers every licence on the install: one install has one
operator, and there is no per-seller administrator. Tenant filtering applies where a tenant
scope is active, which today is the payment webhook; an administrator's commands see every
tenant.

From the command line:

```
bastionary payment providers
bastionary payment checkout stripe myapp --success https://myapp.example/ok --cancel https://myapp.example/
bastionary payment portal LICENSE_ID --return https://myapp.example/account
bastionary payment refund LICENSE_ID
bastionary payment cancel LICENSE_ID
```

The hosted admin pages deliberately carry no payment screens: selling is your business,
done through the API or the CLI.
