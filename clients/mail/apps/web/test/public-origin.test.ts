import { describe, expect, it } from "vitest";
import { publicOrigin } from "@/lib/config/site";

describe("publicOrigin", () => {
  it("uses the configured public URL behind a reverse proxy", () => {
    expect(publicOrigin("https://localhost:3150", "https://mail.example.com/")).toBe(
      "https://mail.example.com",
    );
  });

  it("drops any path in the configured URL", () => {
    expect(publicOrigin("http://127.0.0.1:3000", "https://mail.example.com/app")).toBe(
      "https://mail.example.com",
    );
  });

  it("falls back to the request origin when no public URL is set", () => {
    expect(publicOrigin("http://localhost:3000", undefined)).toBe("http://localhost:3000");
    expect(publicOrigin("http://localhost:3000", "  ")).toBe("http://localhost:3000");
  });

  it("falls back to the request origin when the configured URL is not a URL", () => {
    expect(publicOrigin("http://localhost:3000", "not a url")).toBe("http://localhost:3000");
  });
});
