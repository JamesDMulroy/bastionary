import { afterEach, describe, expect, it, vi } from "vitest";

import { checkApiVersion } from "../src/lib/api-version";

// The proxy refuses JMAP calls without X-API-Version (api-version.ts). The browser
// client must send it on the session GET and on every method call, or sign-in works
// but the composer never loads an identity and Send stays disabled.
describe("browser JMAP client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.resetModules();
  });

  it("sends an accepted X-API-Version on every proxy request", async () => {
    const seen: Headers[] = [];
    vi.stubGlobal("fetch", vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
      const headers = new Headers(init?.headers);
      seen.push(headers);
      const ok = checkApiVersion({ headers } as never).valid;
      if (!ok) return new Response("{}", { status: 400 });
      const body = init?.method === "POST"
        ? { methodResponses: [["Identity/get", { accountId: "a", list: [], state: "s" }, "0"]], sessionState: "s" }
        : { apiUrl: "/jmap", accounts: { a: {} }, primaryAccounts: {}, capabilities: {}, username: "u", state: "s",
            downloadUrl: "", uploadUrl: "", eventSourceUrl: "" };
      return new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } });
    }));

    const { createBrowserJmapClient } = await import("../src/lib/jmap/client");
    const client = await createBrowserJmapClient();
    await client.identityGet({ accountId: "a" });

    expect(seen.length).toBeGreaterThanOrEqual(2);
    for (const headers of seen) {
      expect(checkApiVersion({ headers } as never).valid).toBe(true);
    }
  });
});
