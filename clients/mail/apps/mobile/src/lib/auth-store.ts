import type { TokenResponse } from "expo-auth-session";
import * as SecureStore from "expo-secure-store";

const AUTH_SESSION_KEY = "bastionary.mail.auth.session";
const EXPIRY_SKEW_MS = 60_000;

export interface StoredAuthSession {
  accessToken: string;
  refreshToken: string | null;
  tokenType: string;
  expiresAt: number | null;
  issuedAt: number | null;
  idToken: string | null;
  scope: string | null;
}

export function normalizeTokenResponse(
  response: TokenResponse,
  previous?: StoredAuthSession | null,
): StoredAuthSession {
  const issuedAtSeconds = response.issuedAt ?? Math.floor(Date.now() / 1000);
  const expiresAt =
    typeof response.expiresIn === "number" ? (issuedAtSeconds + response.expiresIn) * 1000 : previous?.expiresAt ?? null;

  return {
    accessToken: response.accessToken,
    refreshToken: response.refreshToken ?? previous?.refreshToken ?? null,
    tokenType: response.tokenType ?? previous?.tokenType ?? "Bearer",
    expiresAt,
    issuedAt: issuedAtSeconds * 1000,
    idToken: typeof response.idToken === "string" ? response.idToken : previous?.idToken ?? null,
    scope: typeof response.scope === "string" ? response.scope : previous?.scope ?? null,
  };
}

export function isSessionExpired(session: StoredAuthSession): boolean {
  if (!session.expiresAt) {
    return false;
  }

  return Date.now() >= session.expiresAt - EXPIRY_SKEW_MS;
}

export async function readAuthSession(): Promise<StoredAuthSession | null> {
  const raw = await SecureStore.getItemAsync(AUTH_SESSION_KEY);
  if (!raw) {
    return null;
  }

  return JSON.parse(raw) as StoredAuthSession;
}

export async function writeAuthSession(session: StoredAuthSession): Promise<void> {
  await SecureStore.setItemAsync(AUTH_SESSION_KEY, JSON.stringify(session));
}

export async function clearAuthSession(): Promise<void> {
  await SecureStore.deleteItemAsync(AUTH_SESSION_KEY);
}
