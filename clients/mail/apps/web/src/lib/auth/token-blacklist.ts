/**
 * JWT Revocation via JTI Token Blacklist
 *
 * When a user logs out, their JWT's JTI (JWT ID) claim is added to a Redis
 * denylist with a TTL matching the token's remaining lifetime. On each auth
 * request, we check if the JTI is in the blacklist before accepting the token.
 *
 * This prevents compromised tokens from being used after logout.
 */

import { createClient, type RedisClientType } from "redis";

let redisClient: RedisClientType | null = null;

/**
 * Lazy-initialize Redis client on first use.
 * Throws if REDIS_URL env var is not set.
 */
function getRedisClient(): RedisClientType {
  if (!redisClient) {
    const redisUrl = process.env.REDIS_URL;
    if (!redisUrl) {
      throw new Error(
        "REDIS_URL not configured. JWT revocation requires Redis. Set REDIS_URL env var.",
      );
    }

    redisClient = createClient({ url: redisUrl });
    redisClient.on("error", (err) => {
      console.error("Redis client error:", err);
      // Don't throw; let auth continue with degraded revocation support
    });

    // Fire and forget — don't block auth on connection
    redisClient.connect().catch((err) => {
      console.error("Failed to connect to Redis:", err);
    });
  }

  return redisClient;
}

/**
 * Add a JWT's JTI to the blacklist with a TTL.
 *
 * @param jti - The unique JWT ID claim
 * @param expiresAt - The UTC timestamp when the token naturally expires
 */
export async function revokeToken(jti: string, expiresAt: Date): Promise<void> {
  if (!jti) {
    console.warn("revokeToken: jti is empty, skipping");
    return;
  }

  try {
    const client = getRedisClient();
    const now = Date.now();
    const ttlMs = expiresAt.getTime() - now;
    const ttlSeconds = Math.max(1, Math.floor(ttlMs / 1000));

    const key = `revoked-jti:${jti}`;
    await client.setEx(key, ttlSeconds, "1");

    console.info(`JWT revoked: jti=${jti}, ttl=${ttlSeconds}s`);
  } catch (err) {
    console.error("Failed to revoke token:", err);
    // Don't throw; let logout succeed even if revocation fails
  }
}

/**
 * Check if a JWT's JTI has been revoked.
 *
 * @param jti - The unique JWT ID claim
 * @returns true if the JTI is in the blacklist (token revoked)
 */
export async function isTokenRevoked(jti: string): Promise<boolean> {
  if (!jti) {
    return false;
  }

  try {
    const client = getRedisClient();
    const key = `revoked-jti:${jti}`;
    const revoked = await client.exists(key);
    return revoked === 1;
  } catch (err) {
    console.error("Failed to check token revocation status:", err);
    // In production a revocation list we cannot read means we cannot trust the
    // token: fail closed. In development, keep working without Redis.
    return process.env.NODE_ENV === "production";
  }
}

/**
 * Cleanup: close Redis connection gracefully.
 * Call on server shutdown.
 */
export async function closeRedisClient(): Promise<void> {
  if (redisClient?.isOpen) {
    await redisClient.quit();
    redisClient = null;
  }
}
