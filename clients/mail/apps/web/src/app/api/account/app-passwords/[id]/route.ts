import { proxyAppPasswords } from "@/lib/mail/app-passwords-proxy";
import { type NextRequest, NextResponse } from "next/server";

// DELETE /api/account/app-passwords/{id} -> revokes it; sign-ins with it stop at once
export async function DELETE(request: NextRequest, context: { params: Promise<{ id: string }> }) {
  const { id } = await context.params;
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(id)) {
    return NextResponse.json({ error: "not_found" }, { status: 404 });
  }
  return proxyAppPasswords(request, `/${id}`);
}
