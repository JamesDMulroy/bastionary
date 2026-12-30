import { describe, expect, it } from "vitest";
import { isWellFormedArmoredKey } from "../src/lib/crypto/pgp";

const block = (label: string, body = "xsBNBGZ0") =>
  [`-----BEGIN PGP ${label} KEY BLOCK-----`, "", body, `-----END PGP ${label} KEY BLOCK-----`].join(
    "\r\n",
  );

describe("isWellFormedArmoredKey", () => {
  it("accepts a block of the expected kind, CRLF or LF", () => {
    expect(isWellFormedArmoredKey(block("PUBLIC"), "public")).toBe(true);
    expect(isWellFormedArmoredKey(block("PRIVATE").replace(/\r\n/g, "\n"), "private")).toBe(true);
  });

  it("rejects the other kind", () => {
    expect(isWellFormedArmoredKey(block("PRIVATE"), "public")).toBe(false);
    expect(isWellFormedArmoredKey(block("PUBLIC"), "private")).toBe(false);
  });

  it("rejects a missing or reversed END marker", () => {
    expect(isWellFormedArmoredKey("-----BEGIN PGP PUBLIC KEY BLOCK-----\nxsBN", "public")).toBe(false);
    const reversed = "-----END PGP PUBLIC KEY BLOCK-----\n-----BEGIN PGP PUBLIC KEY BLOCK-----";
    expect(isWellFormedArmoredKey(reversed, "public")).toBe(false);
  });
});
