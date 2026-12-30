# BastionaryMail SDK — Open Design Questions

> Status: **draft / pre-implementation.** Tracks the unresolved design
> decisions for `@bastionary/mail-sdk` (the embeddable mail SDK).
> The v0.0.1 skeleton ships type stubs only; `mount()` is not yet
> implemented. Each question below must be answered before v0.0.2.
>
> Scope: the SDK lets an app on a self-hosted Bastionary embed BastionaryMail surfaces
> (inbox, composer, thread reader) inside that app.

## 1. Embed model

Do we embed via an `<iframe>` pointing at the operator's own mail web app, or via a
React component tree mounted directly into the host app's DOM?

- **iframe** — hard origin isolation, no CSS/JS bleed, simplest CSP story,
  but cross-frame messaging adds latency and the host cannot theme it.
- **in-DOM mount** — native theming and zero message-passing latency, but
  the host's CSS reset and our Tailwind layer must be reconciled.

Leaning iframe for v0.0.2 (security-first); revisit in-DOM once the
tenant-theming contract (Q4) is settled.

## 2. Authentication handoff

How does the embedded surface obtain a session? Options: (a) the host
passes a short-lived tenant-scoped JWT minted by Bastionary's OIDC
bridge, which the SDK exchanges for a mail-account session; (b) silent
cookie SSO when the host app shares a parent domain with the mail web app.
Decide which is the v0.0.2 default and whether (b) is even offered to
third-party-domain hosts.

## 3. Surface granularity

What is the smallest mountable unit — a whole `MountTarget` ("inbox",
"composer", "reader"), or finer-grained widgets (a single thread, an
unread badge count)? Finer granularity multiplies the API surface and
the event contract (Q6). v0.0.2 should ship the three coarse targets
only.

## 4. Theming contract

How much of the BastionaryMail design system does a tenant control?
Proposal: expose a small token map (`brand`, `accent`, `surface`,
`radius`, `font`) via `EmbedOptions.theme`, validated against a schema —
never raw CSS injection. Confirm the token list and whether dark-mode is
host-driven or auto.

## 5. Feature toggles

`FeatureToggles` lets a tenant disable surfaces (e.g. no PGP UI, no
calendar tab) per plan tier. Question: are toggles enforced client-side
only (cosmetic) or also server-side at the JMAP proxy? Security says
server-side; we must define where the toggle set is authoritative.

## 6. Event contract

What events does `EmbedHandle` emit back to the host? Minimum:
`ready`, `error`, `unread-count`, `compose-sent`, `navigate`. Decide
the payload shape, whether events are batched, and whether the host can
*send* commands back (e.g. "open compose") — i.e. is the channel
bidirectional in v0.0.2 or emit-only.

## 7. Versioning & compatibility

The SDK and a self-hosted mail web app are upgraded independently. How
do we guarantee a host pinned to SDK `0.0.x` keeps working when the
operator upgrades the mail web app? Proposal: a
`/api/sdk/manifest` capability endpoint the SDK negotiates against on
`mount()`, plus a documented N-2 support window.

## 8. Bundle size & delivery

Is the SDK delivered as an npm package the host bundles, a single
`<script>` tag served by the operator's own mail web app, or both? A
served loader keeps the host bundle tiny and upgrades with the mail app;
an npm package gives type safety and offline builds. Likely both, with
the npm package as the typed thin wrapper over the served loader.

## 9. Failure & offline behaviour

What does an embedded surface render when the operator's mail host is
unreachable or the tenant JWT expires mid-session? Define the degraded states (skeleton, retry banner, hard
error) and which ones emit an `error` event vs. silently retry.

## 10. Out of scope

Explicitly **not** in v0.0.2: native mobile embedding (the SDK is web
DOM only — mobile hosts use the Expo app), offline message drafting
inside the embed, multi-account switching from within an embed, and any
admin/provisioning UI (that stays in the Bastionary admin console).
These are recorded here so reviewers do not file them as gaps.
