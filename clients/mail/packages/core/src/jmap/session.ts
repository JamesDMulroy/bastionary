import {
  type Account,
  type JMAPCapabilityUri,
  type JMAPSession,
  JMAP_MAIL_CAPABILITY_URI,
} from "./types";

export interface JMAPAuthBearer {
  type: "bearer";
  token: string;
}

export interface JMAPAuthBasic {
  type: "basic";
  username: string;
  password: string;
}

export interface JMAPAuthHeader {
  type: "header";
  value: string;
}

export type JMAPAuth = JMAPAuthBearer | JMAPAuthBasic | JMAPAuthHeader;

export interface SessionRequestOptions {
  auth?: JMAPAuth | undefined;
  authHeader?: string | undefined;
  fetchImpl?: (typeof fetch) | undefined;
  headers?: HeadersInit | undefined;
}

const DEFAULT_FETCH: typeof fetch = (...args) => fetch(...args);

function normalizeHost(host: string): string {
  const trimmed = host.trim();
  if (trimmed.startsWith("https://")) {
    return trimmed.replace(/\/+$/, "");
  }
  if (trimmed.startsWith("http://")) {
    return `https://${trimmed.slice("http://".length).replace(/\/+$/, "")}`;
  }
  return `https://${trimmed.replace(/\/+$/, "")}`;
}

function base64Encode(value: string): string {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const bytes = new TextEncoder().encode(value);
  let output = "";

  for (let index = 0; index < bytes.length; index += 3) {
    const chunk =
      ((bytes[index] ?? 0) << 16) | ((bytes[index + 1] ?? 0) << 8) | (bytes[index + 2] ?? 0);

    output += alphabet[(chunk >> 18) & 63] ?? "";
    output += alphabet[(chunk >> 12) & 63] ?? "";
    output += index + 1 < bytes.length ? (alphabet[(chunk >> 6) & 63] ?? "") : "=";
    output += index + 2 < bytes.length ? (alphabet[chunk & 63] ?? "") : "=";
  }

  return output;
}

export function buildAuthorizationHeader(auth?: JMAPAuth, authHeader?: string): string | undefined {
  if (authHeader) {
    return authHeader;
  }

  if (!auth) {
    return undefined;
  }

  if (auth.type === "header") {
    return auth.value;
  }

  if (auth.type === "bearer") {
    return `Bearer ${auth.token}`;
  }

  return `Basic ${base64Encode(`${auth.username}:${auth.password}`)}`;
}

function buildHeaders(options: SessionRequestOptions): Headers {
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  const authorization = buildAuthorizationHeader(options.auth, options.authHeader);
  if (authorization) {
    headers.set("Authorization", authorization);
  }
  return headers;
}

function ensureJsonResponse(response: Response, body: unknown): JMAPSession {
  if (!response.ok) {
    const detail =
      typeof body === "object" && body !== null && "detail" in body
        ? String((body as { detail?: unknown }).detail)
        : response.statusText;
    throw new Error(`JMAP session discovery failed with ${response.status}: ${detail}`);
  }

  if (typeof body !== "object" || body === null || !("apiUrl" in body)) {
    throw new Error("JMAP session discovery returned an invalid response body.");
  }

  return body as JMAPSession;
}

export async function discoverSession(
  host: string,
  options: SessionRequestOptions = {},
): Promise<JMAPSession> {
  const fetchImpl = options.fetchImpl ?? DEFAULT_FETCH;
  const baseUrl = normalizeHost(host);
  const sessionUrl = `${baseUrl}/.well-known/jmap`;
  const response = await fetchImpl(sessionUrl, {
    method: "GET",
    headers: buildHeaders(options),
  });
  const payload = (await response.json()) as unknown;
  const session = ensureJsonResponse(response, payload);
  return { ...session, sessionUrl };
}

export async function refreshSession(
  session: JMAPSession,
  options: SessionRequestOptions = {},
): Promise<JMAPSession> {
  const fetchImpl = options.fetchImpl ?? DEFAULT_FETCH;
  const sessionUrl = session.sessionUrl ?? new URL("/.well-known/jmap", session.apiUrl).toString();
  const response = await fetchImpl(sessionUrl, {
    method: "GET",
    headers: buildHeaders(options),
  });
  const payload = (await response.json()) as unknown;
  const refreshed = ensureJsonResponse(response, payload);
  return { ...refreshed, sessionUrl };
}

export function getPrimaryAccount(
  session: JMAPSession,
  capability: JMAPCapabilityUri = JMAP_MAIL_CAPABILITY_URI,
): { accountId: string; account: Account } {
  const accountId = session.primaryAccounts[capability];
  if (!accountId) {
    throw new Error(`No primary account is available for capability ${capability}.`);
  }

  const account = session.accounts[accountId];
  if (!account) {
    throw new Error(`Primary account ${accountId} is missing from the session accounts map.`);
  }

  return { accountId, account };
}
