import { buildMime } from "../mime/build.mjs";
import { makeMessageId } from "../mime/messageId.mjs";

const DAY_MS = 24 * 60 * 60 * 1000;
const BULK_PRECEDENCE = new Set(["bulk", "list", "junk"]);
const SYSTEM_PREFIXES = ["mailer-daemon", "postmaster", "noreply", "no-reply"];

function extractAddress(from) {
  const text = String(from ?? "").trim();
  const angle = text.match(/<([^<>]*)>\s*$/);
  return (angle ? angle[1] : text).trim().toLowerCase();
}

function headerValue(headers, name) {
  const value = headers?.[name];
  if (value === undefined || value === null) return undefined;
  return String(Array.isArray(value) ? value[0] : value).trim().toLowerCase();
}

export function shouldAutoReply({
  headers,
  from,
  ownAddresses,
  alreadyRepliedTo,
  now,
  windowDays = 7,
}) {
  const autoSubmitted = headerValue(headers, "auto-submitted");
  if (autoSubmitted !== undefined && autoSubmitted !== "no") {
    return { reply: false, reason: "auto-submitted" };
  }

  const precedence = headerValue(headers, "precedence");
  if (precedence !== undefined && BULK_PRECEDENCE.has(precedence)) {
    return { reply: false, reason: "precedence-bulk" };
  }

  if (headers && ("list-id" in headers || "list-unsubscribe" in headers)) {
    return { reply: false, reason: "mailing-list" };
  }

  const address = extractAddress(from);
  const localPart = address.split("@")[0];
  if (SYSTEM_PREFIXES.some((prefix) => localPart.startsWith(prefix))) {
    return { reply: false, reason: "system-sender" };
  }

  const own = new Set((ownAddresses ?? []).map((a) => String(a).trim().toLowerCase()));
  if (own.has(address)) {
    return { reply: false, reason: "own-address" };
  }

  const lastReply = alreadyRepliedTo?.get(address);
  if (lastReply !== undefined && now - lastReply < windowDays * DAY_MS) {
    return { reply: false, reason: "recently-replied" };
  }

  return { reply: true, reason: "ok" };
}

// True when the response is switched on and `now` falls inside its dates.
export function vacationActive(vacation, now) {
  if (!vacation?.isEnabled) return false;
  if (vacation.fromDate && now < Date.parse(vacation.fromDate)) return false;
  if (vacation.toDate && now >= Date.parse(vacation.toDate)) return false;
  return true;
}

const LOOP_HEADERS = ["auto-submitted", "precedence", "list-id", "list-unsubscribe"];

// The out-of-office reply for one delivered message, or null when none is due.
// RFC 3834: answer the envelope sender only, only mail addressed to us in To/Cc,
// at most once per sender per 7 days, and mark the reply so it is never answered.
export function planVacationReply({ store, account, parsed, mailFrom, now }) {
  if (typeof store.getVacationResponse !== "function") return null;
  const vacation = store.getVacationResponse(account.id);
  if (!vacationActive(vacation, now)) return null;
  const sender = String(mailFrom ?? "").trim().toLowerCase();
  if (!sender || !sender.includes("@")) return null;

  const own = [account.email, ...(store.listIdentities?.(account.id) ?? []).map((i) => i.email)]
    .filter(Boolean).map((a) => String(a).toLowerCase());
  const addressed = [...(parsed.to ?? []), ...(parsed.cc ?? [])]
    .some((a) => own.includes(String(a.email ?? "").toLowerCase()));
  if (!addressed) return null;

  const headers = {};
  for (const name of LOOP_HEADERS) {
    const value = parsed.header?.(name);
    if (value != null) headers[name] = value;
  }
  const replied = { get: (address) => store.vacationRepliedAt(account.id, address) };
  const verdict = shouldAutoReply({ headers, from: sender, ownAddresses: own, alreadyRepliedTo: replied, now });
  if (!verdict.reply) return null;

  const domain = String(account.email).split("@")[1] || "localhost";
  const original = parsed.subject ?? "";
  const body = buildMime({
    from: [{ email: account.email }],
    to: [{ email: sender }],
    subject: vacation.subject || `Auto: ${original}`.trim(),
    textBody: vacation.textBody ?? (vacation.htmlBody ? null : "This is an automatic reply."),
    htmlBody: vacation.htmlBody ?? null,
    messageId: makeMessageId(domain, now),
    inReplyTo: parsed.messageId ?? null,
    references: parsed.messageId ? [...(parsed.references ?? []), parsed.messageId] : [],
    sentAt: now,
  });
  return { to: sender, raw: `Auto-Submitted: auto-replied\r\nX-Auto-Response-Suppress: All\r\n${body}` };
}
