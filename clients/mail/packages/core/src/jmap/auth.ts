import { type JMAPAuth, type SessionRequestOptions, discoverSession } from "./session";
import type { JMAPSession } from "./types";

export { buildAuthorizationHeader } from "./session";
export type { JMAPAuth } from "./session";

export async function discoverSessionUrl(
  host: string,
  options?: SessionRequestOptions,
): Promise<string> {
  const session = await discoverSession(host, options);
  if (!session.sessionUrl) {
    throw new Error("JMAP session discovery did not return a sessionUrl.");
  }
  return session.sessionUrl;
}

export async function authenticatePassword(
  host: string,
  username: string,
  password: string,
  options?: { fetchImpl?: typeof fetch; headers?: HeadersInit },
): Promise<{ session: JMAPSession; auth: JMAPAuth }> {
  const auth: JMAPAuth = { type: "basic", username, password };
  const session = await discoverSession(host, {
    auth,
    fetchImpl: options?.fetchImpl,
    headers: options?.headers,
  });
  return { session, auth };
}
