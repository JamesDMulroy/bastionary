// @bastionary/mail-sdk: embeddable mail SDK (skeleton).
//
// Scope is being designed. See docs/sdk-design-questions.md for the open
// questions that gate the v0.0.2 surface. The exports below are the
// minimum API a tenant integration needs to mount, theme, listen, and
// unmount a mail surface.

import type { EmbedHandle, EmbedOptions, TenantContext } from "./types.js";

export type {
  EmbedHandle,
  EmbedOptions,
  EmbedSurface,
  EmbedEvents,
  FeatureToggles,
  TenantContext,
} from "./types.js";

export interface MountTarget {
  el: HTMLElement;
}

/**
 * Mount a BastionaryMail surface into a host application.
 *
 * v0.0.1 skeleton: throws if called. The full implementation depends on the
 * design decisions captured in docs/sdk-design-questions.md (especially
 * Q1 embed model: iframe vs. web component, and Q2 auth flow).
 *
 * Once those decisions land, this function will:
 *   - Validate `opts.tenant` is the result of a `tenant()` call.
 *   - Construct a same-origin or sandboxed iframe (per Q1) pointing at
 *     `${opts.tenant.baseUrl}/embed/${opts.surface}`.
 *   - Pass `opts.tenant.authToken` via postMessage handshake (per Q2).
 *   - Return an `EmbedHandle` whose `on(event, ...)` accepts the events
 *     declared in `EmbedEvents`.
 */
export function mount(_target: MountTarget, _opts: EmbedOptions): EmbedHandle {
  throw new Error(
    "@bastionary/mail-sdk: mount() not yet implemented (v0.0.1 skeleton). " +
      "v0.0.2 implementation is gated on design answers in " +
      "clients/mail/docs/sdk-design-questions.md (Q1-Q9).",
  );
}

/**
 * Build a tenant context object for use with mount().
 */
export function tenant(opts: TenantContext): TenantContext {
  if (!opts.tenantId || !opts.baseUrl || !opts.authToken) {
    throw new Error("@bastionary/mail-sdk: tenant() requires tenantId, baseUrl, and authToken.");
  }
  return Object.freeze({ ...opts });
}

export const VERSION = "0.0.1";
