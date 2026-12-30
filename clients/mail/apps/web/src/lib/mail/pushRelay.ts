// apps/web/src/lib/mail/pushRelay.ts
//
// JMAP Push Relay scaffolding — typed subscription registry + APNs/FCM
// payload formatters that match the published wire shapes (Apple
// `aps.alert.{title,body}` + alert badge + thread-id; Google FCM
// `notification.{title,body}` + `data` payload).
//
// The actual HTTP/2 APNs and HTTP FCM transports land later; this file
// is the data-plane: a relay process consumes JMAP push events,
// instantiates `PushPayload` objects, calls the formatters, and ships
// the resulting JSON over to APNs/FCM. SubscriptionStore is in-memory
// (Map-backed) so it works for unit tests and single-process deploys
// without pulling in Redis on day one.
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

export type PushPlatform = "apns" | "fcm";

export interface PushSubscription {
  /** APNs device token (hex) or FCM registration token. */
  token: string;
  platform: PushPlatform;
  /** Stable client-side device identifier (used for unregister-by-device). */
  deviceId: string;
  /** Bastionary user id this device is bound to. */
  userId: string;
}

export interface PushPayload {
  /** JMAP message id of the new message. */
  messageId: string;
  /** JMAP thread id (used for collapsing notifications). */
  threadId: string;
  /** Display name of the sender. */
  fromName: string;
  /** Short preview of the message — already truncated by the producer. */
  snippet: string;
  /** Unread badge count for the user's primary inbox after this message. */
  badge: number;
}

// ── Wire-shape types (subset, what we actually populate) ─────────────

export interface ApnsPayload {
  aps: {
    alert: { title: string; body: string };
    badge: number;
    sound: "default";
    "thread-id": string;
    "mutable-content": 1;
  };
  bm: { messageId: string; threadId: string };
}

export interface FcmPayload {
  notification: { title: string; body: string };
  data: {
    messageId: string;
    threadId: string;
    badge: string; // FCM data values are always strings
  };
  android: { priority: "high"; collapse_key: string };
  apns?: undefined;
}

/**
 * Build an APNs payload per Apple's "Generating a Remote Notification"
 * guide — `aps.alert` with title+body, badge, sound, thread-id for
 * notification grouping, mutable-content so the iOS app can decrypt
 * end-to-end-encrypted snippets at delivery time. Custom Bastionary
 * fields go in the top-level `bm` object (Apple allows arbitrary keys
 * outside the `aps` reserved namespace).
 */
export function formatAPNsPayload(p: PushPayload): ApnsPayload {
  return {
    aps: {
      alert: { title: p.fromName, body: p.snippet },
      badge: p.badge,
      sound: "default",
      "thread-id": p.threadId,
      "mutable-content": 1,
    },
    bm: { messageId: p.messageId, threadId: p.threadId },
  };
}

/**
 * Build an FCM HTTP-v1 payload — Google requires `data` values to be
 * strings, and we use `collapse_key` (set to the threadId) so multiple
 * messages in the same conversation collapse to a single Android
 * notification.
 */
export function formatFCMPayload(p: PushPayload): FcmPayload {
  return {
    notification: { title: p.fromName, body: p.snippet },
    data: {
      messageId: p.messageId,
      threadId: p.threadId,
      badge: String(p.badge),
    },
    android: { priority: "high", collapse_key: p.threadId },
  };
}

// ── Subscription store ───────────────────────────────────────────────

export interface DispatchTarget {
  subscription: PushSubscription;
  payload: ApnsPayload | FcmPayload;
}

/**
 * In-memory push subscription registry. Keys subscriptions by
 * `${userId}:${deviceId}` so re-registration from the same device
 * replaces the prior token rather than duplicating notifications.
 */
export class SubscriptionStore {
  private byKey = new Map<string, PushSubscription>();

  private static key(userId: string, deviceId: string): string {
    return `${userId}:${deviceId}`;
  }

  register(sub: PushSubscription): void {
    this.byKey.set(SubscriptionStore.key(sub.userId, sub.deviceId), sub);
  }

  unregister(userId: string, deviceId: string): boolean {
    return this.byKey.delete(SubscriptionStore.key(userId, deviceId));
  }

  listForUser(userId: string): PushSubscription[] {
    const out: PushSubscription[] = [];
    for (const sub of this.byKey.values()) {
      if (sub.userId === userId) out.push(sub);
    }
    return out;
  }

  /**
   * Build the per-platform formatted payloads for a single push event.
   * Returns the dispatch list — the actual HTTP transport is the caller's
   * responsibility (and lives in the relay daemon, not here).
   */
  dispatch(userId: string, payload: PushPayload): DispatchTarget[] {
    const targets: DispatchTarget[] = [];
    for (const sub of this.listForUser(userId)) {
      const formatted =
        sub.platform === "apns" ? formatAPNsPayload(payload) : formatFCMPayload(payload);
      targets.push({ subscription: sub, payload: formatted });
    }
    return targets;
  }

  /** Total number of registered subscriptions (testing convenience). */
  size(): number {
    return this.byKey.size;
  }
}
