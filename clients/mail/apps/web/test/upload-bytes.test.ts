import { describe, expect, it } from "vitest";
import { BodyTooLargeError, readBytesCapped } from "../src/lib/request-size-limit";

function binary(bytes: Uint8Array): Request {
  const body = new ReadableStream<Uint8Array>({
    start(c) {
      for (let i = 0; i < bytes.length; i += 7) c.enqueue(bytes.slice(i, i + 7));
      c.close();
    },
  });
  return new Request("http://x/api/jmap/upload", { method: "POST", body, duplex: "half" } as RequestInit);
}

describe("readBytesCapped", () => {
  it("returns the exact bytes of a binary upload, including bytes that are not valid UTF-8", async () => {
    const bytes = new Uint8Array([0x25, 0x50, 0x44, 0x46, 0xff, 0xfe, 0x00, 0x80, 0xc3, 0x28, 0x01]);
    const read = await readBytesCapped(binary(bytes), 64);
    expect(Array.from(read)).toEqual(Array.from(bytes));
  });

  it("stops a streamed body that passes the cap", async () => {
    await expect(readBytesCapped(binary(new Uint8Array(100)), 50)).rejects.toBeInstanceOf(BodyTooLargeError);
  });

  it("refuses a declared length above the cap before reading", async () => {
    const req = new Request("http://x/", { method: "POST", body: "abc", headers: { "content-length": "999" } });
    await expect(readBytesCapped(req, 10)).rejects.toBeInstanceOf(BodyTooLargeError);
  });
});
