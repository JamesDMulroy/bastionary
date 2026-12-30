import type { EmailBodyPartCreate } from "./types";

/**
 * A body part for Email/set create (RFC 8621 4.6). Send only partId and type:
 * strict JMAP servers reject the read-side fields, even as null
 * ("Headers have to be set individually").
 */
export function bodyPartForCreate(partId: string, type: "text/plain" | "text/html"): EmailBodyPartCreate {
  return { partId, type };
}
