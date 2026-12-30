import { afterEach, describe, expect, it, vi } from "vitest";
import type { NextRequest } from "next/server";
import { checkRateLimit } from "./rate-limit";
import { checkRequestSize } from "./request-size-limit";
import { logger } from "./logger";

const req = (length: string | null) => ({
  headers: new Headers(length === null ? {} : { "content-length": length }),
}) as NextRequest;

afterEach(() => vi.restoreAllMocks());

describe("rejection telemetry", () => {
  it("emits a bounded warning only for rate-limit rejection without exposing the key", () => {
    const warn = vi.spyOn(logger, "warn").mockImplementation(() => {});
    const key = "synthetic-only-unique-rate-key";
    expect(checkRateLimit(key, { limit: 1, windowMs: 60000 })).toEqual({ limited: false });
    expect(warn).not.toHaveBeenCalled();
    const denied = checkRateLimit(key, { limit: 1, windowMs: 60000 });
    expect(denied.limited).toBe(true);
    expect(denied.retryAfter).toBeGreaterThan(0);
    expect(warn).toHaveBeenCalledTimes(1);
    expect(warn).toHaveBeenCalledWith("rate_limit_rejected", { reason: "threshold_exceeded" });
    expect(JSON.stringify(warn.mock.calls)).not.toContain(key);
  });
  it("preserves 413 response shape and avoids raw length text in warnings", async () => {
    const warn = vi.spyOn(logger, "warn").mockImplementation(() => {});
    expect(checkRequestSize(req(null), 16)).toBeNull();
    expect(checkRequestSize(req("16"), 16)).toBeNull();
    expect(warn).not.toHaveBeenCalled();
    for (const [length, reason] of [["17", "limit_exceeded"], ["synthetic-invalid", "invalid_length"]]) {
      const response = checkRequestSize(req(length), 16);
      expect(response?.status).toBe(413);
      expect(await response?.json()).toMatchObject({ error: "payload_too_large" });
      expect(warn).toHaveBeenLastCalledWith("request_size_rejected", { reason });
    }
    expect(warn).toHaveBeenCalledTimes(2);
    expect(JSON.stringify(warn.mock.calls)).not.toContain("synthetic-invalid");
  });
});
