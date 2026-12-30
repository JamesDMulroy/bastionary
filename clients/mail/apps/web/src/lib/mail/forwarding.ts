// apps/web/src/lib/mail/forwarding.ts
//
// Forwarding incoming mail to one other address (the mail server's vendor
// extension urn:bastionary:params:jmap:forwarding). A new destination gets a
// 6-digit code by mail; forwarding there starts only once that code is entered.

import type { JMAPInvocation, JMAPResponse } from "@bastionary-mail/core";

export const JMAP_FORWARDING_CAPABILITY = "urn:bastionary:params:jmap:forwarding";

export interface ForwardingState {
  /** The verified destination, or null when nothing is forwarded. */
  address: string | null;
  /** Keep a copy in this mailbox as well as forwarding it. */
  keepCopy: boolean;
  verified: boolean;
  /** A destination waiting for its code, or null. */
  pendingAddress: string | null;
}

export interface ForwardingResult extends ForwardingState {
  ok: boolean;
  /** Why the server refused, when ok is false. */
  reason: string | null;
}

/** The part of JMAPClient this module needs, so tests can pass a fake. */
export interface ForwardingInvoker {
  invoke(methodCalls: JMAPInvocation[]): Promise<JMAPResponse>;
}

export class ForwardingError extends Error {
  readonly type: string;
  constructor(type: string, description?: string) {
    super(description ? `${type}: ${description}` : type);
    this.name = "ForwardingError";
    this.type = type;
  }
}

function result(args: Record<string, unknown>): ForwardingResult {
  const text = (v: unknown) => (typeof v === "string" ? v : null);
  return {
    address: text(args.address),
    keepCopy: args.keepCopy !== false,
    verified: args.verified === true,
    pendingAddress: text(args.pendingAddress),
    ok: args.ok !== false,
    reason: text(args.reason),
  };
}

async function call(client: ForwardingInvoker, method: string, args: Record<string, unknown>): Promise<ForwardingResult> {
  const res = await client.invoke([[method, args, "f0"]]);
  const hit = res.methodResponses.find((r) => r[2] === "f0");
  if (!hit) throw new ForwardingError("serverFail", "no response from the mail server");
  const [name, out] = hit;
  if (name === "error") {
    throw new ForwardingError(String(out.type ?? "serverFail"), out.description as string | undefined);
  }
  return result(out);
}

export function getForwarding(client: ForwardingInvoker): Promise<ForwardingResult> {
  return call(client, "Forwarding/get", {});
}

/** Ask for a new destination (mails a code), change keepCopy, or pass null to stop forwarding. */
export function setForwarding(client: ForwardingInvoker, address: string | null, keepCopy = true): Promise<ForwardingResult> {
  return call(client, "Forwarding/set", { address, keepCopy });
}

export function verifyForwarding(client: ForwardingInvoker, code: string): Promise<ForwardingResult> {
  return call(client, "Forwarding/verify", { code });
}

const REASONS: Record<string, string> = {
  empty: "Enter the address to forward to.",
  bad_syntax: "That does not look like an email address.",
  too_long: "That address is too long.",
  self: "That is one of your own addresses.",
  rate_limited: "Too many codes sent in the last hour. Try again later.",
  cannot_send: "This server cannot send mail yet, so it cannot send the code.",
  wrong_code: "That code is not right. Check the email and try again.",
  too_many_attempts: "Too many wrong codes. Ask for a new one.",
  no_pending_code: "The code has expired. Ask for a new one.",
};

/** A sentence for the user, for a refusal reason from the server. */
export function reasonText(reason: string | null): string {
  if (!reason) return "";
  return REASONS[reason] ?? "The mail server refused the change.";
}
