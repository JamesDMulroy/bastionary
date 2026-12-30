import { describe, it, expect, beforeEach } from "vitest";
import { enforceJmapMethodLimit, getJmapMethodLimitConfig, formatJmapRateLimitError } from "./jmap-rate-limit";

describe("jmap-rate-limit", () => {
  const userId = "test-user-123";

  beforeEach(() => {
    // Note: In real tests with persistent state, you'd need to clear the rate-limit store
    // For now, we'll use different userIds per test to avoid cross-test pollution
  });

  it("should allow requests under limit", () => {
    const result = enforceJmapMethodLimit("Email/query", `${userId}-1`);
    expect(result.limited).toBe(false);
    expect(result.retryAfter).toBeUndefined();
  });

  it("should block requests over limit", () => {
    const testUser = `${userId}-2`;
    const config = getJmapMethodLimitConfig("Email/query");
    expect(config).toBeDefined();

    if (!config) return;

    // Make requests up to the limit
    for (let i = 0; i < config.limit; i++) {
      const result = enforceJmapMethodLimit("Email/query", testUser);
      expect(result.limited).toBe(false);
    }

    // The next request should be blocked
    const result = enforceJmapMethodLimit("Email/query", testUser);
    expect(result.limited).toBe(true);
    expect(result.retryAfter).toBeGreaterThan(0);
  });

  it("should have different limits for different methods", () => {
    const emailQueryConfig = getJmapMethodLimitConfig("Email/query");
    const emailGetConfig = getJmapMethodLimitConfig("Email/get");

    expect(emailQueryConfig).toBeDefined();
    expect(emailGetConfig).toBeDefined();

    if (emailQueryConfig && emailGetConfig) {
      // Email/query has lower limit than Email/get (prevents enumeration)
      expect(emailQueryConfig.limit).toBeLessThan(emailGetConfig.limit);
    }
  });

  it("should return undefined for unknown methods", () => {
    const config = getJmapMethodLimitConfig("UnknownMethod/call");
    expect(config).toBeUndefined();
  });

  it("should not rate-limit unknown methods", () => {
    const result = enforceJmapMethodLimit("UnknownMethod/call", userId);
    expect(result.limited).toBe(false);
  });

  it("should format error messages correctly", () => {
    const message = formatJmapRateLimitError("Email/query", 30);
    expect(message).toContain("Email/query");
    expect(message).toContain("30");
  });

  it("should isolate rate limits per user", () => {
    const user1 = `${userId}-3`;
    const user2 = `${userId}-4`;

    const config = getJmapMethodLimitConfig("Email/query");
    if (!config) return;

    // Fill user1's limit
    for (let i = 0; i < config.limit; i++) {
      enforceJmapMethodLimit("Email/query", user1);
    }

    // user1 should be limited
    let result = enforceJmapMethodLimit("Email/query", user1);
    expect(result.limited).toBe(true);

    // user2 should not be limited
    result = enforceJmapMethodLimit("Email/query", user2);
    expect(result.limited).toBe(false);
  });
});
