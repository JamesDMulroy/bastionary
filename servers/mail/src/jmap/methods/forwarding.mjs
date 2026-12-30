// Forwarding/get, Forwarding/set, Forwarding/verify (vendor capability
// urn:bastionary:params:jmap:forwarding): send a copy of incoming mail to one
// other address. A new destination only starts receiving mail after its owner
// types back a 6-digit code mailed to it, so nobody can point an account's mail
// at an address they do not control, or use a forward to spam a stranger.
//
// The pending code lives in memory only (its SHA-256, never the code itself).
// A restart drops it; the user just asks for a new code. Until the new address
// is verified, any already verified forward keeps working unchanged.

import { createHash, randomInt, timingSafeEqual } from "node:crypto";
import { jmapError } from "../dispatch.mjs";
import { acctOf } from "../common.mjs";
import { validateForwardAddress } from "../../forward/address.mjs";
import { buildMime } from "../../mime/build.mjs";
import { makeMessageId } from "../../mime/messageId.mjs";

const CODE_TTL_MS = 30 * 60 * 1000;
const MAX_ATTEMPTS = 5;
const MAX_SENDS_PER_HOUR = 5;
const HOUR_MS = 60 * 60 * 1000;

const hashCode = (code) => createHash("sha256").update(String(code)).digest();
const sixDigits = () => String(randomInt(0, 1_000_000)).padStart(6, "0");

function confirmationMail({ from, to, code, now }) {
  const domain = String(from).split("@")[1] || "localhost";
  const body = buildMime({
    from: [{ email: from }],
    to: [{ email: to }],
    subject: `Your forwarding code: ${code}`,
    textBody:
      `${from} asked to forward its incoming mail to this address.\r\n\r\n` +
      `To allow it, enter this code in the mail settings: ${code}\r\n\r\n` +
      "The code works for 30 minutes. If you did not expect this, ignore this message: " +
      "nothing is forwarded to you unless the code is entered.\r\n",
    htmlBody: null,
    messageId: makeMessageId(domain, now),
    sentAt: now,
  });
  return `Auto-Submitted: auto-generated\r\nX-Auto-Response-Suppress: All\r\n${body}`;
}

export function createForwardingHandlers(store, deps = {}) {
  const now = deps.now ?? (() => Date.now());
  const transport = deps.transport ?? null;
  const newCode = deps.newCode ?? sixDigits;
  const pending = new Map(); // accountId -> { address, keepCopy, hash, expiresAt, attempts }
  const sends = new Map(); // accountId -> send timestamps in the last hour

  const livePending = (accountId) => {
    const p = pending.get(accountId);
    if (p && p.expiresAt <= now()) { pending.delete(accountId); return null; }
    return p ?? null;
  };

  const ownAddresses = (accountId) => {
    const account = store.getAccount(accountId);
    const identities = store.listIdentities?.(accountId) ?? [];
    return [account?.email, ...identities.map((i) => i.email)]
      .filter(Boolean).map((a) => String(a).trim().toLowerCase());
  };

  const view = (accountId) => {
    const f = store.getForwarding(accountId);
    const p = livePending(accountId);
    return {
      accountId,
      state: store.stateOf(accountId, "Forwarding"),
      address: f?.address ?? null,
      keepCopy: f?.keepCopy ?? true,
      verified: f?.verified === true,
      pendingAddress: p?.address ?? null,
    };
  };

  return {
    "Forwarding/get": (args, ctx) => view(acctOf(args, ctx)),

    "Forwarding/set": async (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const keepCopy = args.keepCopy === undefined ? true : args.keepCopy;
      if (typeof keepCopy !== "boolean") throw jmapError("invalidArguments");

      if (args.address === null) {
        pending.delete(accountId);
        if (store.getForwarding(accountId)) store.clearForwarding(accountId);
        return { ...view(accountId), ok: true };
      }
      if (typeof args.address !== "string") throw jmapError("invalidArguments");

      const own = ownAddresses(accountId);
      const checked = validateForwardAddress(args.address, own[0]);
      if (!checked.ok) return { ...view(accountId), ok: false, reason: checked.reason };
      if (own.includes(checked.address)) return { ...view(accountId), ok: false, reason: "self" };

      const current = store.getForwarding(accountId);
      if (current?.verified === true && current.address.toLowerCase() === checked.address) {
        store.setForwarding(accountId, { address: current.address, keepCopy, verified: true });
        pending.delete(accountId);
        return { ...view(accountId), ok: true };
      }

      if (!transport) return { ...view(accountId), ok: false, reason: "cannot_send" };
      const t = now();
      const recent = (sends.get(accountId) ?? []).filter((at) => t - at < HOUR_MS);
      if (recent.length >= MAX_SENDS_PER_HOUR) {
        sends.set(accountId, recent);
        return { ...view(accountId), ok: false, reason: "rate_limited" };
      }

      const code = newCode();
      const from = own[0];
      await transport.send({ mailFrom: from, rcptTo: [checked.address], raw: confirmationMail({ from, to: checked.address, code, now: t }) });
      recent.push(t);
      sends.set(accountId, recent);
      pending.set(accountId, { address: checked.address, keepCopy, hash: hashCode(code), expiresAt: t + CODE_TTL_MS, attempts: 0 });
      return { ...view(accountId), ok: true };
    },

    "Forwarding/verify": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const p = livePending(accountId);
      if (!p) return { ...view(accountId), ok: false, reason: "no_pending_code" };
      const code = typeof args.code === "string" ? args.code.trim() : "";
      p.attempts += 1;
      const match = /^\d{6}$/.test(code) && timingSafeEqual(hashCode(code), p.hash);
      if (!match) {
        if (p.attempts >= MAX_ATTEMPTS) {
          pending.delete(accountId);
          return { ...view(accountId), ok: false, reason: "too_many_attempts" };
        }
        return { ...view(accountId), ok: false, reason: "wrong_code" };
      }
      pending.delete(accountId);
      store.setForwarding(accountId, { address: p.address, keepCopy: p.keepCopy, verified: true });
      return { ...view(accountId), ok: true };
    },
  };
}
