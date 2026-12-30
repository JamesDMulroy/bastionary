/**
 * API version checking middleware.
 * Ensures clients send X-API-Version header on JMAP/API calls.
 */

import type { NextRequest } from "next/server";
import { NextResponse } from "next/server";

const CURRENT_API_VERSION = "1.0.0";
const REQUIRED_API_VERSION_HEADER = "1.0";

export function checkApiVersion(request: NextRequest): { valid: boolean; error?: string } {
  const versionHeader = request.headers.get("X-API-Version");

  if (!versionHeader) {
    return {
      valid: false,
      error: `Missing X-API-Version header. Current version: ${CURRENT_API_VERSION}`,
    };
  }

  // Simple semver check: require major.minor format
  if (!versionHeader.match(/^\d+\.\d+/)) {
    return {
      valid: false,
      error: `Invalid X-API-Version format. Expected format: major.minor (e.g., ${REQUIRED_API_VERSION_HEADER})`,
    };
  }

  // Extract major.minor
  const [clientMajor, clientMinor] = versionHeader.split(".").map(Number);
  const [serverMajor, serverMinor] = REQUIRED_API_VERSION_HEADER.split(".").map(Number);

  // Allow same major version, any minor (forward/backward compat within major)
  if (clientMajor !== serverMajor) {
    return {
      valid: false,
      error: `API version mismatch. Client: ${versionHeader}, Server: ${CURRENT_API_VERSION}. Major version must match.`,
    };
  }

  return { valid: true };
}

/**
 * Middleware wrapper to check API version and return 400 if missing/invalid.
 */
export function requireApiVersion(
  handler: (request: NextRequest) => Response | Promise<Response>,
) {
  return async (request: NextRequest) => {
    const versionCheck = checkApiVersion(request);

    if (!versionCheck.valid) {
      return NextResponse.json(
        {
          error: "api_version_required",
          message: versionCheck.error,
        },
        {
          status: 400,
          headers: { "X-API-Version": CURRENT_API_VERSION },
        }
      );
    }

    // Add server version to response headers
    const response = await handler(request);
    response.headers.set("X-API-Version", CURRENT_API_VERSION);
    return response;
  };
}
