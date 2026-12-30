import { proxyAppPasswords } from "@/lib/mail/app-passwords-proxy";
import { readJsonCapped } from "@/lib/request-size-limit";
import { type NextRequest, NextResponse } from "next/server";

// GET  /api/account/app-passwords        -> { list: [{ id, label, createdAt, lastUsedAt }] }
// POST /api/account/app-passwords {label} -> the new password, its secret shown this once
export async function GET(request: NextRequest) {
  return proxyAppPasswords(request, "");
}

export async function POST(request: NextRequest) {
  let body: unknown;
  try {
    body = await readJsonCapped(request);
  } catch {
    return NextResponse.json({ error: "invalid_json" }, { status: 400 });
  }
  const label = typeof (body as { label?: unknown })?.label === "string" ? (body as { label: string }).label : "";
  return proxyAppPasswords(request, "", JSON.stringify({ label: label.trim().slice(0, 64) }));
}
