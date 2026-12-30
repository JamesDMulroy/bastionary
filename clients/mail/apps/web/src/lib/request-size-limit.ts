/**
 * Request body size limit enforcement.
 * Prevents large payload DoS attacks on JMAP endpoints.
 */

import type { NextRequest } from "next/server";
import { NextResponse } from "next/server";
import { logger } from "./logger";

const DEFAULT_SIZE_LIMIT = 10 * 1024 * 1024; // 10 MB

/**
 * Check if request body exceeds size limit.
 * Returns error response if limit exceeded, null otherwise.
 */
export function checkRequestSize(
  request: NextRequest,
  limitBytes: number = DEFAULT_SIZE_LIMIT
): NextResponse | null {
  const contentLength = request.headers.get("content-length");

  if (!contentLength) {
    // No Content-Length header; allow (body will be checked on read)
    return null;
  }

  const size = Number.parseInt(contentLength, 10);

  if (Number.isNaN(size) || size > limitBytes) {
    logger.warn("request_size_rejected", { reason: Number.isNaN(size) ? "invalid_length" : "limit_exceeded" });
    const limitMB = limitBytes / (1024 * 1024);
    return NextResponse.json(
      {
        error: "payload_too_large",
        message: `Request body exceeds ${limitMB}MB limit`,
      },
      {
        status: 413,
        headers: {
          "Content-Type": "application/json",
        },
      }
    );
  }

  return null;
}

/**
 * Middleware wrapper for request size checking.
 * Use in route handlers like:
 *   const sizeError = enforceRequestSize(request, 10 * 1024 * 1024);
 *   if (sizeError) return sizeError;
 */
export function enforceRequestSize(
  request: NextRequest,
  limitBytes: number = DEFAULT_SIZE_LIMIT
): NextResponse | null {
  return checkRequestSize(request, limitBytes);
}

export class BodyTooLargeError extends Error {
  constructor(readonly limitBytes: number) {
    super("payload_too_large");
  }
}

/**
 * Read a request body as bytes, stopping once it passes limitBytes.
 * Content-Length can be missing (chunked) or false, so the bytes are counted as they arrive.
 */
export async function readBytesCapped(
  request: Request,
  limitBytes: number = DEFAULT_SIZE_LIMIT,
): Promise<Uint8Array<ArrayBuffer>> {
  const declared = request.headers.get("content-length");
  if (declared !== null) {
    const size = Number.parseInt(declared, 10);
    if (Number.isNaN(size) || size > limitBytes) throw new BodyTooLargeError(limitBytes);
  }
  if (!request.body) return new Uint8Array(0);
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let seen = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    seen += value.byteLength;
    if (seen > limitBytes) {
      await reader.cancel().catch(() => undefined);
      throw new BodyTooLargeError(limitBytes);
    }
    chunks.push(value);
  }
  const all = new Uint8Array(seen);
  let at = 0;
  for (const c of chunks) {
    all.set(c, at);
    at += c.byteLength;
  }
  return all;
}

/** Read a request body as text, with the same cap as readBytesCapped. */
export async function readBodyCapped(
  request: Request,
  limitBytes: number = DEFAULT_SIZE_LIMIT,
): Promise<string> {
  return new TextDecoder().decode(await readBytesCapped(request, limitBytes));
}

/** Default cap for the small JSON bodies of the mail action routes. */
export const JSON_BODY_LIMIT = 1024 * 1024; // 1 MB

/** Parse a JSON body read through readBodyCapped. Throws on oversize or bad JSON. */
export async function readJsonCapped(
  request: Request,
  limitBytes: number = JSON_BODY_LIMIT,
): Promise<unknown> {
  return JSON.parse(await readBodyCapped(request, limitBytes));
}
