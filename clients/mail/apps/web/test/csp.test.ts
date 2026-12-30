import { describe, expect, it } from "vitest";
import { contentSecurityPolicy, requestIsHttps } from "@/lib/config/csp";

describe("mail CSP", () => {
  it("allows inline style attributes but keeps <style> and scripts on the nonce", () => {
    const csp = contentSecurityPolicy("abc", "", true);
    expect(csp).toContain("style-src 'self' 'nonce-abc'");
    expect(csp).toContain("style-src-attr 'unsafe-inline'");
    expect(csp).toContain("script-src 'self' 'nonce-abc' 'strict-dynamic'");
    expect(csp).not.toMatch(/script-src[^;]*unsafe-inline/);
  });

  it("allows eval only for the dev server", () => {
    expect(contentSecurityPolicy("n", "", true)).not.toContain("unsafe-eval");
    expect(contentSecurityPolicy("n", "", true, true)).toContain(
      "script-src 'self' 'nonce-n' 'strict-dynamic' 'unsafe-eval'",
    );
  });

  it("upgrades to https only when served over https", () => {
    expect(contentSecurityPolicy("n", "", true)).toContain("upgrade-insecure-requests");
    expect(contentSecurityPolicy("n", "", false)).not.toContain("upgrade-insecure-requests");
  });

  it("lets the browser reach the Bastionary server, including websockets", () => {
    expect(contentSecurityPolicy("n", "https://id.example.org", true)).toContain(
      "connect-src 'self' https://id.example.org wss://id.example.org",
    );
  });

  it("reads https from the proxy header first, then the URL", () => {
    expect(requestIsHttps("https", "http:")).toBe(true);
    expect(requestIsHttps("http", "https:")).toBe(false);
    expect(requestIsHttps("https, http", "http:")).toBe(true);
    expect(requestIsHttps(null, "https:")).toBe(true);
    expect(requestIsHttps(null, "http:")).toBe(false);
  });
});
