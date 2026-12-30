import { describe, it, expect } from "vitest";
import { validateMimeTypeWithMagicBytes } from "../src/lib/mail/attachments";

describe("validateMimeTypeWithMagicBytes", () => {
  it("should reject a file with .exe magic bytes (MZ header) even if named differently", async () => {
    // Create a File with MZ header (0x4D 0x5A) but named .pdf
    const exeMagic = new Uint8Array([0x4d, 0x5a, 0x90, 0x00, 0x03, 0x00]);
    const blob = new Blob([exeMagic], { type: "application/pdf" });
    const file = new File([blob], "document.pdf", { type: "application/pdf" });

    const result = await validateMimeTypeWithMagicBytes(file);
    expect(result.ok).toBe(false);
    expect(result.reason).toContain("executable");
  });

  it("should reject a file with .exe extension", async () => {
    const blob = new Blob([new Uint8Array([0x00, 0x00])], { type: "application/x-msdownload" });
    const file = new File([blob], "script.exe", { type: "application/x-msdownload" });

    const result = await validateMimeTypeWithMagicBytes(file);
    expect(result.ok).toBe(false);
    expect(result.reason).toContain("blocked");
  });

  it("should reject a file with .vbs magic bytes (UTF-16LE BOM)", async () => {
    const vbsMagic = new Uint8Array([0xff, 0xfe, 0x80, 0x00]);
    const blob = new Blob([vbsMagic], { type: "text/plain" });
    const file = new File([blob], "script.txt", { type: "text/plain" });

    const result = await validateMimeTypeWithMagicBytes(file);
    expect(result.ok).toBe(false);
    expect(result.reason).toContain("script");
  });

  it("should accept a valid PDF file (PDF magic bytes)", async () => {
    // PDF magic: %PDF (0x25 0x50 0x44 0x46)
    const pdfMagic = new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x34]);
    const blob = new Blob([pdfMagic], { type: "application/pdf" });
    const file = new File([blob], "document.pdf", { type: "application/pdf" });

    const result = await validateMimeTypeWithMagicBytes(file);
    expect(result.ok).toBe(true);
  });

  it("should accept a valid image file (PNG magic bytes)", async () => {
    // PNG magic: 0x89 0x50 0x4E 0x47 (PNG)
    const pngMagic = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
    const blob = new Blob([pngMagic], { type: "image/png" });
    const file = new File([blob], "image.png", { type: "image/png" });

    const result = await validateMimeTypeWithMagicBytes(file);
    expect(result.ok).toBe(true);
  });

  it("should reject a ZIP file with .exe filename", async () => {
    // ZIP magic: 0x50 0x4B 0x03 0x04 (PK signature)
    const zipMagic = new Uint8Array([0x50, 0x4b, 0x03, 0x04, 0x14, 0x00]);
    const blob = new Blob([zipMagic], { type: "application/zip" });
    const file = new File([blob], "archive.exe", { type: "application/zip" });

    const result = await validateMimeTypeWithMagicBytes(file);
    expect(result.ok).toBe(false);
    expect(result.reason).toContain("spoofing");
  });

  it("should accept a valid ZIP file with .zip filename", async () => {
    // ZIP magic: 0x50 0x4B 0x03 0x04
    const zipMagic = new Uint8Array([0x50, 0x4b, 0x03, 0x04, 0x14, 0x00]);
    const blob = new Blob([zipMagic], { type: "application/zip" });
    const file = new File([blob], "archive.zip", { type: "application/zip" });

    const result = await validateMimeTypeWithMagicBytes(file);
    expect(result.ok).toBe(true);
  });

  it("should accept a plaintext file even without explicit content-type", async () => {
    const blob = new Blob(["Hello world"]);
    const file = new File([blob], "file.txt"); // No explicit type, defaults to ""

    const result = await validateMimeTypeWithMagicBytes(file);
    // Empty type defaults to "application/octet-stream" which is acceptable
    // This is per the validateMimeTypeWithMagicBytes logic: file.type || "application/octet-stream"
    expect(result.ok).toBe(true);
  });
});
