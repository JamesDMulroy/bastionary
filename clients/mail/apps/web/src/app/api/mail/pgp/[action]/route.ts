import { readJsonCapped } from "@/lib/request-size-limit";
// apps/web/src/app/api/mail/pgp/[action]/route.ts
//
// PGP REST endpoint family. Routes:
//   GET    /api/mail/pgp/keys                    — list keys for the caller
//   POST   /api/mail/pgp/keys                    — import key {kind, armored}
//   POST   /api/mail/pgp/encrypt                 — {plaintext, recipientKeyIds, signerKeyId?}
//   POST   /api/mail/pgp/decrypt                 — {armoredMessage, privateKeyId}
//   POST   /api/mail/pgp/sign                    — {plaintext, signerKeyId, detached?}
//   POST   /api/mail/pgp/verify                  — {plaintextOrSigned, detachedSignature?, publicKeyIds}
//   DELETE /api/mail/pgp/keys?id=...             — remove key
//   GET    /api/mail/pgp/export?id=...           — export armored key
//
// All operations are scoped to `session.user.subject` so a tenant
// cannot see or operate on another tenant's keys via URL guessing.
//
// Created 2026-05-04 to back the Built-in PGP Crypto feature.

import { getServerSession } from "@/lib/auth/server-session";
import {
  type PgpFailureKind,
  type PgpKeyKind,
  decryptMessage,
  encryptToRecipients,
  getDefaultPgpKeyStore,
  signMessage,
  verifySignature,
} from "@/lib/crypto/pgp";
import { type NextRequest, NextResponse } from "next/server";

const ACTIONS = new Set(["keys", "encrypt", "decrypt", "sign", "verify", "export"]);

function failureStatus(kind: PgpFailureKind): number {
  switch (kind) {
    case "openpgp_not_installed":
      return 503;
    case "key_not_found":
      return 404;
    case "no_private_key":
    case "no_public_key":
    case "invalid_armor":
      return 400;
    case "decrypt_failed":
    case "verify_failed":
      return 422;
    default:
      return 500;
  }
}

async function readJson(
  request: NextRequest,
): Promise<{ ok: true; body: unknown } | { ok: false; response: NextResponse }> {
  try {
    const body = await readJsonCapped(request);
    return { ok: true, body };
  } catch {
    return {
      ok: false,
      response: NextResponse.json({ ok: false, error: "invalid_json" }, { status: 400 }),
    };
  }
}

export async function GET(
  request: NextRequest,
  ctx: { params: Promise<{ action: string }> },
): Promise<NextResponse> {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ ok: false, error: "unauthorized" }, { status: 401 });
  const { action } = await ctx.params;
  if (!ACTIONS.has(action))
    return NextResponse.json({ ok: false, error: "unknown_action" }, { status: 404 });

  const ownerId = session.user.subject;
  const store = getDefaultPgpKeyStore();

  if (action === "keys") {
    const keys = store.list(ownerId).map((k) => ({
      id: k.id,
      kind: k.kind,
      fingerprint: k.fingerprint,
      userId: k.userId,
      importedAtIso: k.importedAtIso,
    }));
    return NextResponse.json({ ok: true, keys });
  }

  if (action === "export") {
    const id = new URL(request.url).searchParams.get("id");
    if (!id) return NextResponse.json({ ok: false, error: "missing_id" }, { status: 400 });
    const armored = store.export(ownerId, id);
    if (!armored) return NextResponse.json({ ok: false, error: "key_not_found" }, { status: 404 });
    return new NextResponse(armored, {
      status: 200,
      headers: { "Content-Type": "application/pgp-keys" },
    });
  }

  return NextResponse.json({ ok: false, error: "method_not_allowed_for_action" }, { status: 405 });
}

export async function POST(
  request: NextRequest,
  ctx: { params: Promise<{ action: string }> },
): Promise<NextResponse> {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ ok: false, error: "unauthorized" }, { status: 401 });
  const { action } = await ctx.params;
  if (!ACTIONS.has(action))
    return NextResponse.json({ ok: false, error: "unknown_action" }, { status: 404 });

  const ownerId = session.user.subject;
  const store = getDefaultPgpKeyStore();

  const parsed = await readJson(request);
  if (!parsed.ok) return parsed.response;
  const body = parsed.body as Record<string, unknown> | null;
  if (!body || typeof body !== "object") {
    return NextResponse.json({ ok: false, error: "invalid_body" }, { status: 400 });
  }

  if (action === "keys") {
    const kind = body.kind;
    const armored = body.armored;
    if (kind !== "public" && kind !== "private")
      return NextResponse.json({ ok: false, error: "invalid_kind" }, { status: 400 });
    if (typeof armored !== "string" || armored.length === 0)
      return NextResponse.json({ ok: false, error: "invalid_armored" }, { status: 400 });
    const result = await store.import(ownerId, kind as PgpKeyKind, armored);
    if (!result.ok)
      return NextResponse.json(
        { ok: false, error: result.reason, detail: result.detail },
        { status: failureStatus(result.reason) },
      );
    return NextResponse.json(
      {
        ok: true,
        record: {
          id: result.record.id,
          kind: result.record.kind,
          fingerprint: result.record.fingerprint,
          userId: result.record.userId,
          importedAtIso: result.record.importedAtIso,
        },
      },
      { status: 201 },
    );
  }

  if (action === "encrypt") {
    const plaintext = body.plaintext;
    const recipientKeyIds = body.recipientKeyIds;
    const signerKeyId = body.signerKeyId;
    if (typeof plaintext !== "string")
      return NextResponse.json({ ok: false, error: "invalid_plaintext" }, { status: 400 });
    if (
      !Array.isArray(recipientKeyIds) ||
      !recipientKeyIds.every((x) => typeof x === "string") ||
      recipientKeyIds.length === 0
    ) {
      return NextResponse.json({ ok: false, error: "invalid_recipient_key_ids" }, { status: 400 });
    }
    const out = await encryptToRecipients({
      plaintext,
      recipientKeyIds: recipientKeyIds as string[],
      signerKeyId: typeof signerKeyId === "string" ? signerKeyId : undefined,
      ownerId,
      store,
    });
    if (!out.ok)
      return NextResponse.json(
        { ok: false, error: out.reason, detail: out.detail },
        { status: failureStatus(out.reason) },
      );
    return NextResponse.json({ ok: true, armored: out.armored, recipients: out.recipients });
  }

  if (action === "decrypt") {
    const armoredMessage = body.armoredMessage;
    const privateKeyId = body.privateKeyId;
    if (typeof armoredMessage !== "string" || armoredMessage.length === 0)
      return NextResponse.json({ ok: false, error: "invalid_armored_message" }, { status: 400 });
    if (typeof privateKeyId !== "string" || privateKeyId.length === 0)
      return NextResponse.json({ ok: false, error: "invalid_private_key_id" }, { status: 400 });
    const out = await decryptMessage({ armoredMessage, privateKeyId, ownerId, store });
    if (!out.ok)
      return NextResponse.json(
        { ok: false, error: out.reason, detail: out.detail },
        { status: failureStatus(out.reason) },
      );
    return NextResponse.json({ ok: true, plaintext: out.plaintext, decryptedBy: out.decryptedBy });
  }

  if (action === "sign") {
    const plaintext = body.plaintext;
    const signerKeyId = body.signerKeyId;
    const detached = body.detached;
    if (typeof plaintext !== "string")
      return NextResponse.json({ ok: false, error: "invalid_plaintext" }, { status: 400 });
    if (typeof signerKeyId !== "string" || signerKeyId.length === 0)
      return NextResponse.json({ ok: false, error: "invalid_signer_key_id" }, { status: 400 });
    const out = await signMessage({
      plaintext,
      signerKeyId,
      detached: detached === true,
      ownerId,
      store,
    });
    if (!out.ok)
      return NextResponse.json(
        { ok: false, error: out.reason, detail: out.detail },
        { status: failureStatus(out.reason) },
      );
    return NextResponse.json({
      ok: true,
      signature: out.signature,
      signerFingerprint: out.signerFingerprint,
    });
  }

  if (action === "verify") {
    const plaintextOrSigned = body.plaintextOrSigned;
    const detachedSignature = body.detachedSignature;
    const publicKeyIds = body.publicKeyIds;
    if (typeof plaintextOrSigned !== "string" || plaintextOrSigned.length === 0)
      return NextResponse.json(
        { ok: false, error: "invalid_plaintext_or_signed" },
        { status: 400 },
      );
    if (
      !Array.isArray(publicKeyIds) ||
      !publicKeyIds.every((x) => typeof x === "string") ||
      publicKeyIds.length === 0
    ) {
      return NextResponse.json({ ok: false, error: "invalid_public_key_ids" }, { status: 400 });
    }
    const out = await verifySignature({
      plaintextOrSigned,
      detachedSignature: typeof detachedSignature === "string" ? detachedSignature : undefined,
      publicKeyIds: publicKeyIds as string[],
      ownerId,
      store,
    });
    if (!out.ok)
      return NextResponse.json(
        { ok: false, error: out.reason, detail: out.detail },
        { status: failureStatus(out.reason) },
      );
    return NextResponse.json({
      ok: true,
      valid: out.valid,
      signerFingerprints: out.signerFingerprints,
      plaintext: out.plaintext,
    });
  }

  return NextResponse.json({ ok: false, error: "method_not_allowed_for_action" }, { status: 405 });
}

export async function DELETE(
  request: NextRequest,
  ctx: { params: Promise<{ action: string }> },
): Promise<NextResponse> {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ ok: false, error: "unauthorized" }, { status: 401 });
  const { action } = await ctx.params;
  if (action !== "keys")
    return NextResponse.json(
      { ok: false, error: "method_not_allowed_for_action" },
      { status: 405 },
    );

  const id = new URL(request.url).searchParams.get("id");
  if (!id) return NextResponse.json({ ok: false, error: "missing_id" }, { status: 400 });

  const ownerId = session.user.subject;
  const store = getDefaultPgpKeyStore();
  const removed = store.remove(ownerId, id);
  if (!removed) return NextResponse.json({ ok: false, error: "key_not_found" }, { status: 404 });
  return NextResponse.json({ ok: true, deleted: id });
}
