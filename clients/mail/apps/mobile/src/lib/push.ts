// Push registration scaffold — JMAP-push -> APNs/FCM relay bridge. See infra/push-relay/.
import { Platform } from "react-native";

export type PushPlatform = "ios" | "android";

export interface PushRegistration {
  token: string;
  platform: PushPlatform;
}

export class PushNotSupportedError extends Error {
  constructor(message = "expo-notifications is not installed in this build.") {
    super(message);
    this.name = "PushNotSupportedError";
  }
}

/** Push relay you run yourself (infra/push-relay). There is no hosted default. */
function relayBaseUrl(override?: string): string {
  const url = (override ?? process.env.EXPO_PUBLIC_PUSH_RELAY_URL ?? "").trim().replace(/\/+$/, "");
  if (!url) {
    throw new Error("EXPO_PUBLIC_PUSH_RELAY_URL is not set: point it at your push relay.");
  }
  return url;
}

async function loadNotificationsModule(): Promise<typeof import("expo-notifications")> {
  try {
    return await import("expo-notifications");
  } catch {
    throw new PushNotSupportedError();
  }
}

export async function getDevicePushToken(): Promise<PushRegistration> {
  const Notifications = await loadNotificationsModule();

  const permission = await Notifications.requestPermissionsAsync();
  if (permission.status !== "granted") {
    throw new Error("Push permission denied");
  }

  if (Platform.OS === "android") {
    await Notifications.setNotificationChannelAsync("mail", {
      name: "Mail",
      importance: 4,
    });
  }

  const devicePushToken = await Notifications.getDevicePushTokenAsync();
  const tokenValue =
    typeof devicePushToken === "string"
      ? devicePushToken
      : devicePushToken?.data ?? "";

  if (!tokenValue) {
    throw new Error("Device push token was empty.");
  }

  const platform: PushPlatform = Platform.OS === "ios" ? "ios" : "android";
  return { token: tokenValue, platform };
}

export async function registerPushTokenWithRelay(args: {
  accountId: string;
  mailbox: string;
  accessToken: string;
  relayBaseUrl?: string;
}): Promise<PushRegistration> {
  const registration = await getDevicePushToken();
  const baseUrl = relayBaseUrl(args.relayBaseUrl);

  const response = await fetch(`${baseUrl}/register`, {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${args.accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      accountId: args.accountId,
      mailbox: args.mailbox,
      platform: registration.platform,
      token: registration.token,
    }),
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(
      `Push relay register failed (${response.status} ${response.statusText}): ${body}`,
    );
  }

  return registration;
}

export async function unregisterPushToken(args: {
  accountId: string;
  token: string;
  accessToken: string;
  relayBaseUrl?: string;
}): Promise<void> {
  const baseUrl = relayBaseUrl(args.relayBaseUrl);
  const response = await fetch(`${baseUrl}/unregister`, {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${args.accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ accountId: args.accountId, token: args.token }),
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(
      `Push relay unregister failed (${response.status} ${response.statusText}): ${body}`,
    );
  }
}
