# Cloudflare outbound email

Cloudflare Email Sending is an outbound transactional email service. Email Routing is its separate inbound forwarding capability. The `cloudflare` adapter uses the documented REST endpoint; it does not require a Worker or an inbound routing change.

## Configuration

Provision these values through the deployment's existing secret/configuration mechanism:

| Setting | Purpose |
| --- | --- |
| `BASTION_CLOUDFLARE_ACCOUNT_ID` | The owning Cloudflare account's 32-character hexadecimal identifier. |
| `BASTION_CLOUDFLARE_EMAIL_TOKEN` | An existing appropriately scoped token with Email Sending Write permission. Never commit or log it. |
| `BASTION_CLOUDFLARE_FROM` | Default sender on an onboarded sending domain. A named mailbox such as `Product <noreply@example.com>` is supported. |
| `BASTION_EMAIL_FROM` | Existing canonical sender override; it continues to take precedence. |
| `BASTION_EMAIL_PROVIDER` | Set to `cloudflare` only after source/runtime and provider acceptance. The existing DB `email_provider` override takes precedence over the environment. |

Provider availability checks the account/token configuration and HTTP client dependency. Availability is not proof of account entitlement, domain DNS health, quota, or message delivery. The configured From domain must be onboarded. Product display names do not change which domain signs a message.

## Delivery behavior

The adapter makes one HTTPS request to the fixed Cloudflare API host with redirects disabled. It accepts a message only when the response includes a valid receipt and the requested recipient is delivered or queued. Permanent bounces and suppressed recipients are failures even if the overall API response is successful. Returned metadata contains sanitized outcome fields rather than upstream bodies, recipient lists, tokens or arbitrary error text.

The durable dispatcher fingerprints the Cloudflare account ID as part of routing, while keeping credentials out of payload history. It refuses a queued job if the configured account changes. Cloudflare is treated as non-idempotent because this integration has no documented same-payload idempotency guarantee. Unknown responses, transport failures and uncertain delivery enter the queue's review path without automatic resend or provider fallback. Only documented no-send transient rejections are eligible for the existing durable retry policy. HTTP 500 responses, including named internal_server and not_implemented errors, do not prove no delivery and remain uncertain without automatic retry or provider fallback; Retry-After does not change that decision. No retry/work/retention cap is added.

## No-send provider acceptance

1. Read account sending limits and require the intended recipient mode. An unresolved quota remains an operational dependency.
2. Read current sending subdomains and preserve all existing DNS records. The provider's DNS preview endpoint is a documented read-only dry-run, although its HTTP method is POST.
3. For explicitly authorized sending domains, create the sending entry, disable message previews, and obtain its generated DNS records. Add only verified missing records at the provider's bounce and DKIM owners; preserve existing inbound MX, apex SPF and DMARC settings.
4. Verify the provider's DNS status and current protected record hashes. Do not call the send endpoint as a health check.
5. Publish reviewed source through the existing release process, verify the runtime configuration, and select the provider through the existing configuration path after all prerequisites are met.

A DNS status check proves configuration, not delivered-message SPF/DKIM headers. A real-recipient send requires separate explicit authorization naming recipient and purpose. Keep previous provider configuration for a deliberate rollback; never automatically fall back after uncertain delivery.

## Browser-readable throttling

CORS wraps rate-limit, body-size and audit short-circuit responses. Security headers remain outermost and the allowed-origin list is unchanged. Allowed browser origins receive the real HTTP 429 and may read `Retry-After`; unapproved origins receive no access grant.

## Verification

Focused tests use an in-memory HTTP transport and an isolated SQLite database. They cover accepted/queued messages, bounce/suppression, documented errors, unknown responses, timeout ambiguity, account-routing changes, credential/header privacy, CORS on actual middleware denials, and current refund licence behavior. No live mail, claim, payment, refund or webhook is generated.

## Official references

- https://developers.cloudflare.com/email-service/api/send-emails/rest-api/
- https://developers.cloudflare.com/api/email-sending/methods/send/
- https://developers.cloudflare.com/api/email-sending/limits/methods/get/
- https://developers.cloudflare.com/api/email-sending/subdomains/methods/preview/
- https://developers.cloudflare.com/api/email-sending/subdomains/methods/create/
- https://developers.cloudflare.com/api/email-sending/subdomains/methods/update/
- https://developers.cloudflare.com/api/email-sending/subdomains/dns/methods/status/
