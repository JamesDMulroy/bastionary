import { NextRequest } from "next/server";
import { describe, expect, it } from "vitest";
import { POST } from "../src/app/api/csp-report/route";

function makeRequest(body: string, contentType: string, contentLength?: string): NextRequest {
  const headers: Record<string, string> = { "content-type": contentType };
  if (contentLength) headers["content-length"] = contentLength;
  return new NextRequest("http://localhost/api/csp-report", {
    method: "POST",
    headers,
    body,
  });
}

describe("POST /api/csp-report", () => {
  it("accepts a legacy application/csp-report body and returns 204", async () => {
    const body = JSON.stringify({
      "csp-report": {
        "document-uri": "https://mail.example.com/inbox",
        "violated-directive": "script-src",
      },
    });
    const res = await POST(makeRequest(body, "application/csp-report"));
    expect(res.status).toBe(204);
    expect(res.headers.get("Cache-Control")).toBe("no-store");
  });

  it("accepts a modern application/reports+json array and returns 204", async () => {
    const body = JSON.stringify([
      {
        type: "csp-violation",
        body: { blocked_url: "https://evil.example", effective_directive: "img-src" },
      },
    ]);
    const res = await POST(makeRequest(body, "application/reports+json"));
    expect(res.status).toBe(204);
  });

  it("returns 204 on a malformed JSON body", async () => {
    const res = await POST(makeRequest("{not json", "application/csp-report"));
    expect(res.status).toBe(204);
  });

  it("rejects an oversized body with 413", async () => {
    const res = await POST(makeRequest("{}", "application/csp-report", String(128 * 1024)));
    expect(res.status).toBe(413);
  });
})
