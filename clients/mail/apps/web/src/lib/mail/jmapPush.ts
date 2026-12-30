// apps/web/src/lib/mail/jmapPush.ts
//
// JMAP Push subscription helpers — RFC 8620 §7.
//
// JMAP defines two server-push transports for state-change notifications:
//   §7.2  Push subscriptions (server POSTs StateChange JSON to a client URL,
//                              registered via PushSubscription objects).
//   §7.3  Connecting to the StateChange channel directly via either an
//         EventSource (text/event-stream) GET against the eventSourceUrl,
//         or a WebSocket subscribe message.
//
// This module is the typed wire layer: subscription scaffolding, StateChange
// parser, and the message-builders for both EventSource and WebSocket
// transports. The actual HTTP / WS transport is the caller's responsibility
// and lives in the relay daemon, not here. Pure TS, no new deps.
//
// Created 2026-05-03.

/**
 * RFC 8620 §7.2 PushSubscription object — registered with the server via
 * `PushSubscription/set`. The server POSTs StateChange JSON bodies to `url`
 * whenever any of the subscribed `types` change for the authenticated
 * account(s). `verificationCode` is echoed by the server in its first
 * `PushVerification` POST so the client can confirm the URL is reachable
 * before activating the subscription.
 */
export interface PushSubscription {
  id: string;
  deviceClientId: string;
  url: string;
  types: string[];
  expires?: number;
  verificationCode: string;
}

/**
 * RFC 8620 §7.4 StateChange object — pushed to subscribers when one or more
 * data types change. The outer map is keyed by accountId; the inner map is
 * type → new state token. Clients compare the new state to their cached
 * state to decide whether to re-fetch.
 */
export interface StateChange {
  changed: Record<string /*accountId*/, Record<string /*type*/, string /*state*/>>;
}

/**
 * Build the body of a `PushSubscription/set` create request — RFC 8620 §7.2.1.
 * The server assigns `id` and (in the verification flow) sets the
 * verification state, so this builder omits both. `expires` and any
 * server-only fields are left to the caller.
 */
export function buildPushSubscription(
  deviceClientId: string,
  url: string,
  types: string[],
): Omit<PushSubscription, "id" | "verificationCode"> {
  return { deviceClientId, url, types };
}

/**
 * RFC 8620 §7.2.2 verification step — the server POSTs a PushVerification
 * object containing a `verificationCode`; the client must update the
 * subscription with the same code to activate it. This stub returns true
 * for any non-empty code; real callers will compare against the value
 * received on the verification webhook.
 */
export function verifyPushSubscription(verificationCode: string): boolean {
  return typeof verificationCode === "string" && verificationCode.length > 0;
}

/**
 * Parse a StateChange JSON body (RFC 8620 §7.4). Returns `null` on any
 * structural mismatch so the caller can drop malformed pushes without
 * throwing.
 */
export function parseStateChange(rawJson: string): StateChange | null {
  let parsed: unknown;
  try {
    parsed = JSON.parse(rawJson);
  } catch {
    return null;
  }
  if (!parsed || typeof parsed !== "object") return null;
  const obj = parsed as Record<string, unknown>;
  // RFC 8620 §7.4: the @type field is "StateChange" but historically some
  // implementations omit it; we accept either as long as `changed` is well
  // formed.
  const changedRaw = obj.changed;
  if (!changedRaw || typeof changedRaw !== "object") return null;
  const out: StateChange["changed"] = {};
  for (const [accountId, typeMap] of Object.entries(changedRaw as Record<string, unknown>)) {
    if (!typeMap || typeof typeMap !== "object") return null;
    const inner: Record<string, string> = {};
    for (const [type, state] of Object.entries(typeMap as Record<string, unknown>)) {
      if (typeof state !== "string") return null;
      inner[type] = state;
    }
    out[accountId] = inner;
  }
  return { changed: out };
}

/**
 * RFC 8620 §7.3 WebSocket subscribe message. The client sends a single
 * JSON-encoded "WebSocketPushEnable" object listing the data types it
 * wants StateChange pushes for; the server responds with WebSocketStateChange
 * frames as state advances. `dataTypes: null` means "all types".
 */
export function wsEventStreamMessage(types: string[], closeAfter?: boolean): string {
  const msg: Record<string, unknown> = {
    "@type": "WebSocketPushEnable",
    dataTypes: types.length > 0 ? types : null,
  };
  if (closeAfter) msg.closeAfter = "state";
  return JSON.stringify(msg);
}

/**
 * RFC 8620 §7.3 EventSource (text/event-stream) querystring. The client
 * issues a GET against the eventSourceUrl with `types` (comma-separated or
 * `*` for all), an optional `closeafter=state` to disconnect after the next
 * state push, and an optional `ping` heartbeat interval (seconds, 0 to
 * disable). Returns the URL-encoded querystring without the leading `?` so
 * callers can append to whatever base URL they already have.
 */
export function eventSourceQueryString(
  types: string[],
  closeAfter?: boolean,
  ping?: number,
): string {
  const params = new URLSearchParams();
  params.set("types", types.length > 0 ? types.join(",") : "*");
  params.set("closeafter", closeAfter ? "state" : "no");
  params.set("ping", typeof ping === "number" && ping >= 0 ? String(Math.floor(ping)) : "0");
  return params.toString();
}
