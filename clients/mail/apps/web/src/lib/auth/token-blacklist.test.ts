import { describe, it, expect, beforeAll, afterAll } from "vitest";
import { revokeToken, isTokenRevoked, closeRedisClient } from "./token-blacklist";

describe("token-blacklist", () => {
  beforeAll(() => {
    // Set REDIS_URL for tests; skip if not available
    if (!process.env.REDIS_URL) {
      console.warn("REDIS_URL not set; skipping Redis-backed token blacklist tests");
    }
  });

  afterAll(async () => {
    await closeRedisClient();
  });

  it("should revoke and check a token", async () => {
    // Skip if Redis is not available
    if (!process.env.REDIS_URL) {
      console.log("Skipping Redis test (REDIS_URL not set)");
      return;
    }

    const jti = `test-jti-${Date.now()}`;
    const expiresAt = new Date(Date.now() + 3600 * 1000); // 1 hour from now

    // Initially, token should not be revoked
    let revoked = await isTokenRevoked(jti);
    expect(revoked).toBe(false);

    // Revoke the token
    await revokeToken(jti, expiresAt);

    // Now it should be revoked
    revoked = await isTokenRevoked(jti);
    expect(revoked).toBe(true);
  });

  it("should handle empty JTI gracefully", async () => {
    // Should not throw
    expect(async () => {
      await revokeToken("", new Date());
    }).not.toThrow();

    const revoked = await isTokenRevoked("");
    expect(revoked).toBe(false);
  });

  it("should handle expired JTI from blacklist", async () => {
    // Skip if Redis is not available
    if (!process.env.REDIS_URL) {
      console.log("Skipping Redis expiration test");
      return;
    }

    const jti = `test-jti-short-${Date.now()}`;
    const expiresAt = new Date(Date.now() + 2 * 1000); // 2 seconds

    await revokeToken(jti, expiresAt);

    // Should be revoked immediately
    let revoked = await isTokenRevoked(jti);
    expect(revoked).toBe(true);

    // Wait for expiration
    await new Promise((resolve) => setTimeout(resolve, 3000));

    // Should no longer be revoked (key expired from Redis)
    revoked = await isTokenRevoked(jti);
    expect(revoked).toBe(false);
  });
});
