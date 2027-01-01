import { describe, expect, it } from "vitest";
import { isSameOrigin, refuseCrossSite } from "@/lib/http/same-origin";

function req(method: string, headers: Record<string, string>) {
  const h = new Headers(headers);
  return { method, headers: { get: (n: string) => h.get(n) } };
}

const HOST = { host: "mail.example.com" };

describe("cross-site guard", () => {
  it("lets the app's own posts through", () => {
    const r = req("POST", { ...HOST, origin: "https://mail.example.com" });
    expect(refuseCrossSite(r, "/api/mail/send")).toBe(false);
  });

  it("refuses a post from another site, including a sibling subdomain", () => {
    for (const origin of ["https://evil.test", "https://other.example.com", "null"]) {
      expect(refuseCrossSite(req("POST", { ...HOST, origin }), "/api/mail/send")).toBe(true);
    }
  });

  it("refuses a state change with no Origin at all", () => {
    for (const method of ["POST", "PUT", "PATCH", "DELETE"]) {
      expect(refuseCrossSite(req(method, HOST), "/api/mail/trash")).toBe(true);
    }
  });

  it("covers logout and refresh, which change the session", () => {
    const r = req("POST", { ...HOST, origin: "https://evil.test" });
    expect(refuseCrossSite(r, "/api/auth/logout")).toBe(true);
    expect(refuseCrossSite(r, "/api/auth/refresh")).toBe(true);
  });

  it("leaves reads, pages and CSP reports alone", () => {
    expect(refuseCrossSite(req("GET", { ...HOST, origin: "https://evil.test" }), "/api/mail/search")).toBe(false);
    expect(refuseCrossSite(req("POST", HOST), "/inbox")).toBe(false);
    expect(refuseCrossSite(req("POST", HOST), "/api/csp-report")).toBe(false);
  });

  it("matches the proxied host when the edge forwards it", () => {
    const r = req("POST", { host: "127.0.0.1:3000", "x-forwarded-host": "mail.example.com", origin: "https://mail.example.com" });
    expect(isSameOrigin(r)).toBe(true);
  });

  it("keeps the app-passwords rule: a foreign Origin is refused even on GET", () => {
    expect(isSameOrigin(req("GET", { ...HOST, origin: "https://evil.test" }))).toBe(false);
    expect(isSameOrigin(req("GET", HOST))).toBe(true);
  });
});
