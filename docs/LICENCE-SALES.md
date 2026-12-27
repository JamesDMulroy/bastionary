# Licence sales (optional)

Bastionary is free and open source, and it sells nothing itself. Some people who run
Bastionary sell their own software and want Bastionary to issue a licence key when a
customer pays. This optional feature does that. It is off by default. When it is off,
checkout, activation and launch-offer claims answer `SALES_DISABLED`, `LAUNCH_OFFER.STATUS`
answers closed, and the Stripe webhook and `/thanks` page answer 404. `LICENSE.MY_MACHINES`
and the feedback commands work either way: they only read licences and store reports.

The feature never stores prices or card data. The price lives in your Stripe account.
Bastionary only names the Stripe price to charge, and on a paid order it issues a licence
key and emails it.

## Turning it on

Set these in the environment (the `.env` file of your instance):

| Setting | Meaning |
|---|---|
| `BASTION_SALES_ENABLED` | `true` to switch the feature on. |
| `BASTION_STRIPE_SECRET_KEY` | A Stripe secret or restricted key that can create and read Checkout Sessions. |
| `BASTION_STRIPE_WEBHOOK_SECRET` | The signing secret of the Stripe webhook endpoint `https://<your host>/api/webhook/stripe`. Subscribe it to `checkout.session.completed` and `charge.refunded` (a full refund revokes the licences of that payment; a partial refund keeps them). |
| `BASTION_SALES_PRODUCTS` | JSON, one entry per product slug. See below. |
| `BASTION_FEEDBACK_NOTIFY_EMAIL` | Optional. Where a short notice of each new feedback report goes. Empty sends none. |

`BASTION_SALES_PRODUCTS` example:

```json
{
  "myapp": {
    "stripe_price_id": "price_123",
    "site_origin": "https://myapp.example",
    "tier": "pro",
    "max_activations": 3,
    "hosted_return": {"display_name": "MyApp", "support_email": "help@myapp.example",
                       "back_path": "/", "accent_color": "#2f6fed"},
    "app_token_signing_key_file": "/etc/bastionary/myapp-ed25519.key",
    "token_tiers": ["pro", "team"],
    "default_token_tier": "pro",
    "mail_from": "MyApp <licences@myapp.example>",
    "allow_promotion_codes": true,
    "launch_offer": {"limit": 100, "require_human": true}
  }
}
```

Only `stripe_price_id` and `site_origin` are required. A product that has no entry
cannot be bought. The product must also exist in Bastionary (`PRODUCT.CREATE`).

- `tier` is the tier of a bought licence (default `standard`); `max_activations` is a
  whole number from 1 to 1000 (default 3).
- `mail_from` sends the licence email from your product's address; empty uses the
  server's default sender. `hosted_return.support_email` is named in the email, and is also its Reply-To
  when it is on the same domain as `mail_from` (a Reply-To on another domain gets mail
  marked as spam).
- `allow_promotion_codes` (default true) lets buyers enter Stripe promotion codes.
- `allow_free_checkout` (default false) issues a licence for an order Stripe completed
  with nothing to pay, such as a 100% promotion code. Without it such an order gets no
  licence.
- `launch_offer.limit` gives the first N people a free licence (tier `launch-offer`), one
  per email. Leave it out for no offer. `require_human` (default true) makes the app send
  `human: true` from a tick box; a hidden `website` field that a bot fills is accepted
  silently and nothing is sent.

## Commands (POST `/api/v1/execute`, no login needed unless noted)

| Command | Params | Result `data` |
|---|---|---|
| `CHECKOUT.CREATE_GUEST_SESSION` | `product_slug`, `success_mode` `site` (with `success_path`) or `hosted`, `cancel_path` | `checkout_url` on `checkout.stripe.com` |
| `LICENSE.ACTIVATE_APP` | `license_key`, `product_slug`, `machine_fingerprint` | `token`; error `DEVICE_LIMIT` when full |
| `LICENSE.MY_MACHINES` | `license_key` | `machines[]`, `max_activations` |
| `LICENSE.RECOVER` | `email`, `product_slug` | the same `sent` message whether or not the email has licences; that product's active keys are emailed. At most 3 an hour per email and 10 per IP |
| `LAUNCH_OFFER.STATUS` | `product_slug` | `open`, `remaining` |
| `LICENSE.CLAIM_LAUNCH_OFFER` | `product_slug`, `email`, `human: true` | `ok` and a neutral message; the key is emailed. `OFFER_ENDED` when all are taken |
| `FEEDBACK.SUBMIT` | `product_slug`, `kind` (`survey` or `issue`), `message`, `app_version`, optional `rating` (1–5), `contact_email`, `license_key` | `received`, `id`, `launch_offer` status |
| `CHECKOUT.CLAIM_ENTITLEMENT` | `product_id` (the slug), `checkout_session_id` | `ok: false, error: "pending"` until the webhook has issued the licence, then `entitlement_token` and `expires_at`; needs sales on |
| `DOWNLOAD.CLAIM_WITH_LICENSE` | `product_id`, `license_key` | `entitlement_token`, `expires_at`; any bad key, product or status gives the same `LICENSE_INVALID` |
| `DOWNLOAD.GET_URL` | `product_id`, `platform` (`windows`, `macos`, `linux`, `android`, `ios`), `entitlement_token` | a single-use `url` that works for 5 minutes, plus `version` and `filename` |
| `FEEDBACK.LIST` | admin only (`sys.admin`); optional `product_slug`, `kind`, `limit`, `offset` | `items[]` |

A claim answers the same way whether or not the email already had a licence, so the
command cannot be used to find out who has one. Feedback stores a hash of any licence
key and a keyed hash of the sender's IP address, never the key or the address itself
(a `contact_email` the sender chooses to give is stored as given), and the notice email
removes the key from the message.

An entitlement lasts 24 hours and gives three download links; claim a new one after
that. A checkout's 24 hours start at the sale, and its session id can be claimed only
once, so a leaked success URL cannot take over the buyer's token; after that the buyer
uses the licence key from the email. Bastionary stores only a hash of the token, and a licence gets at most ten links an
hour. The download commands work whether or not sales are on, so an owner of a key can
always fetch the app.

`success_mode: hosted` sends the customer to Bastionary's own `/thanks` page, which
confirms the payment and says the key is on its way by email. The key itself is never
shown in a browser. `site` sends them back to
`site_origin + success_path`.

## App tokens

`LICENSE.ACTIVATE_APP` returns a token that the desktop app checks offline:
`base64url(payload JSON) "." base64url(Ed25519 signature over the payload bytes)`.
The payload is compact JSON: `product` (the slug), `tier`, `expiry` (Unix seconds or
null), `issued_to_hash` (SHA-256 hex of the machine fingerprint), `issued_at` and
`license_id`. `tier` is the licence's tier when it is listed in the product's
`token_tiers`, otherwise the product's `default_token_tier` (default `pro`).
The private key comes from the product's
`app_token_signing_key_file` (a raw 32-byte seed in standard base64, or a PEM file).
Your app embeds the matching public key. Keep the private key out of git.

## Safety

- The webhook checks Stripe's signature and timestamp (5-minute window) before it reads
  anything, and handles each event once.
- A paid order issues exactly one licence, even if Stripe repeats the event.
- A test-mode order never issues a licence when the server holds a live key, and a live
  order never does under a test key. Without a usable Stripe key no order issues a
  licence at all.
- Bastionary never reads the amount: the price is fixed by `stripe_price_id` when the
  session is made, and only this server can make a session carrying `product_slug`. Keep
  other Stripe payment links in the account from setting that metadata key.
- The webhook refuses a body over 256 KB, counting as it reads when no length is sent; `/thanks` allows 20 views a
  minute per address, since each one asks Stripe.
- Feedback removes anything shaped like a licence key (with dashes, spaces or none)
  from the stored message, and an
  unknown product slug gets the same answer as a real one.
- Guest checkout, activation, launch-offer claims, downloads and feedback are rate
  limited per address.
- The launch offer sends the key only to the email given, so a claim proves the address.
  It does not stop one person claiming with many addresses: keep `limit` small and
  `require_human` on.
- Return paths must be plain site paths: no `//`, no `..`, no other host.
