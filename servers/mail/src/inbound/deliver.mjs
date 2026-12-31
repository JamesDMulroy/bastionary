// Inbound delivery — the bridge from a received SMTP message to the store. Resolves
// each recipient to a local account, parses the MIME, and files the message in that
// account's Inbox (threading auto-applies via the store). Pure w.r.t. its injected
// store; the SMTP transport layer that feeds it lives in smtpServer.mjs (high
// cohesion, low coupling). Unknown recipients are rejected so the SMTP server can
// return 550 at RCPT time rather than silently blackholing mail.

import { parseMime } from "../mime/parse.mjs";
import { storeParsedAttachments } from "../store/blobs.mjs";
import { evaluateSieve } from "../rules/sieve.mjs";
import { planVacationReply } from "../rules/vacation.mjs";
import { parseIcs } from "../calendar/ics.mjs";
import { applyInvitation } from "../calendar/imip.mjs";
import { promises as dns } from "node:dns";
import { authenticateInbound, normalizeAuthservId, unavailableAuthentication } from "../deliverability/authenticate.mjs";
import { classifyInbound } from "../deliverability/spamPolicy.mjs";
import { dmarcInternals } from "../deliverability/dmarc.mjs";
import { wouldExceedQuota, noteUsage } from "../store/quota.mjs";

export const MAILBOX_FULL_REPLY = "4.2.2 Mailbox full, try again later";

// Would this message take the account past its quota? A quota of 0 or null means
// no limit. The message is refused with a temporary 452 so the sender keeps it and
// retries; the owner frees space and the next attempt is delivered.
function overQuota(store, deps, accountId, incomingBytes) {
  return wouldExceedQuota(store, accountId, deps.quotaBytes, incomingBytes);
}

function mailboxFull() {
  const error = new Error("recipient mailbox is over quota");
  error.smtpCode = 452;
  error.smtpMessage = MAILBOX_FULL_REPLY;
  return error;
}

// Apply the account's ACTIVE Sieve script (installed by the client over
// ManageSieve) to a parsed message. Returns the delivery decision:
//   { discard, mailboxIds, keywords } — mailboxIds/keywords already resolved.
// Fail-open on engine errors: a broken script must never lose mail, so any
// evaluation failure falls back to plain Inbox delivery.
function applyRules(store, account, inbox, parsed, rawSize) {
  const fallback = { discard: false, mailboxIds: [inbox.id], keywords: [] };
  let script;
  try {
    script = store.getActiveSieveScript?.(account.id);
  } catch {
    return fallback;
  }
  if (!script) return fallback;
  let verdict;
  try {
    verdict = evaluateSieve(script, { ...parsed, size: rawSize });
  } catch {
    return fallback;
  }
  if (verdict.discard) return { discard: true, mailboxIds: [], keywords: [] };

  // fileinto targets are JMAP mailbox ids (the client's rule editor picks
  // them from Mailbox/get); tolerate a mailbox NAME as a fallback. Unknown
  // targets are skipped rather than misfiling.
  const mailboxes = store.listMailboxes(account.id);
  const targets = [];
  for (const target of verdict.fileinto) {
    const byId = mailboxes.find((m) => m.id === target);
    const byName = byId ?? mailboxes.find((m) => (m.name ?? "").toLowerCase() === target.toLowerCase());
    if (byName && !targets.includes(byName.id)) targets.push(byName.id);
  }
  const keywords = verdict.addKeywords.filter((k) => !verdict.removeKeywords.includes(k));
  return { discard: false, mailboxIds: targets.length ? targets : [inbox.id], keywords };
}

async function evaluateAuthentication(ctx, args, parsed) {
  const { resolver, authservId, now, authenticationTimeoutMs } = ctx;
  let timeout;
  try {
    return await Promise.race([
      authenticateInbound({ ...args, parsed, resolver, authservId, now }),
      new Promise((resolve) => {
        timeout = setTimeout(
          () => resolve(unavailableAuthentication(authservId, "authentication evaluation timed out")),
          authenticationTimeoutMs,
        );
        timeout.unref?.();
      }),
    ]);
  } catch {
    return unavailableAuthentication(authservId);
  } finally {
    if (timeout) clearTimeout(timeout);
  }
}

// True when the header block (text before the first blank line) has our loop-guard header.
export function hasForwardedMarker(raw) {
  const headerBlock = String(raw ?? "").split(/\r?\n\r?\n/, 1)[0];
  return /^X-Bastionary-Forwarded:/im.test(headerBlock);
}

// The verified forwarding rule for this account, unless forwarding is unavailable
// or the message already carries our loop-guard header.
function activeForwarding(store, deps, accountId, raw) {
  if (typeof deps.forward !== "function") return null;
  const fwd = store.getForwarding(accountId);
  if (!fwd || fwd.verified !== true) return null;
  return hasForwardedMarker(raw) ? null : fwd;
}

export function forwardedRaw(raw) {
  return `X-Bastionary-Forwarded: 1\r\n${raw}`;
}

// Send the forwarded copy; true on success. Errors are swallowed (and not logged,
// to keep message data out of logs) so local delivery is never lost.
async function maybeForward(deps, { account, fwd }, raw) {
  try {
    await deps.forward({
      accountId: account.id,
      mailFrom: account.email,
      rcptTo: [fwd.address],
      raw: forwardedRaw(raw),
    });
    return true;
  } catch {
    return false;
  }
}

// Authentication verdicts for the spam policy: the computed result when the SMTP
// peer was evaluated, else the Authentication-Results header of a direct delivery.
// That header is written by whoever sent the message, so it may only make a
// message look worse: a claimed "pass" counts as "none", never as trusted.
function spamAuthInput(authentication, parsed) {
  if (authentication) {
    const { spf, dkim, dmarc } = authentication;
    return { spf: spf?.result, dkim: dkim?.result, dmarc: dmarc?.result, policy: dmarc?.policy };
  }
  const header = String(parsed.header?.("authentication-results") ?? "");
  const pick = (re) => {
    const value = re.exec(header)?.[1]?.toLowerCase();
    return value === "pass" ? "none" : value;
  };
  return {
    spf: pick(/\bspf=(\w+)/i),
    dkim: pick(/\bdkim=(\w+)/i),
    dmarc: pick(/\bdmarc=(\w+)/i),
    policy: pick(/\(p=(\w+)\)/i) ?? pick(/\bpolicy\.dmarc=(\w+)/i),
  };
}

// Junk routing: only when a spam policy is configured, a junk verdict files the mail
// in the account's Junk mailbox with $junk instead of the Sieve fileinto targets and
// suppresses forwarding. Falls back to the unchanged decision if there is no Junk mailbox.
function routeJunk(store, deps, account, decision, auth) {
  if (!deps.spamPolicy || decision.discard) return { decision, junk: false };
  if (!classifyInbound(auth, deps.spamPolicy).junk) return { decision, junk: false };
  const junkBox = store.mailboxByRole(account.id, "junk");
  if (!junkBox) return { decision, junk: false };
  const keywords = decision.keywords.includes("$junk") ? decision.keywords : [...decision.keywords, "$junk"];
  return { decision: { discard: false, mailboxIds: [junkBox.id], keywords }, junk: true };
}

// Resolve every accepted recipient up front, before any side effect.
function planRecipients(store, deps, rcptTo, parsed, raw, authentication = null) {
  const rawSize = Buffer.byteLength(String(raw ?? ""), "utf8");
  const auth = deps.spamPolicy ? spamAuthInput(authentication, parsed) : null;
  return (rcptTo ?? []).map((rcpt) => {
    const email = typeof rcpt === "string" ? rcpt : rcpt.email;
    // RCPT acceptance promises that DATA will either queue every accepted
    // recipient or fail transiently. Never report 250 after silently losing
    // a recipient whose provisioning changed mid-session.
    const account = store.getAccountByEmail(email);
    if (!account) throw new Error("accepted recipient disappeared before delivery");
    if (overQuota(store, deps, account.id, rawSize)) throw mailboxFull();
    const inbox = store.mailboxByRole(account.id, "inbox");
    if (!inbox) throw new Error("accepted recipient has no Inbox");
    // Delivery-time rules: the account's active Sieve script (move/label/discard).
    const ruled = applyRules(store, account, inbox, parsed, rawSize);
    const { decision, junk } = routeJunk(store, deps, account, ruled, auth);
    const fwd = decision.discard || junk ? null : activeForwarding(store, deps, account.id, raw);
    return { email, account, decision, fwd, junk };
  });
}

// A calendar change is taken only from a From address the message proves: a DMARC pass,
// or, where the domain publishes no DMARC policy, an SPF or DKIM pass for the From domain
// (relaxed alignment). Store-level callers have no SMTP peer and no auth data: trusted.
export function calendarSenderTrusted(authentication, fromEmail) {
  if (!authentication) return true;
  const { spf, dkim, dmarc } = authentication;
  if (dmarc?.result === "pass") return true;
  if (dmarc?.result !== "none") return false;
  const addr = String(fromEmail ?? "");
  const domain = addr.slice(addr.lastIndexOf("@") + 1);
  if (!addr.includes("@") || !domain) return false;
  const aligned = (d) => !!d && dmarcInternals.isAligned(d, domain, "r");
  return (spf?.result === "pass" && aligned(spf.domain)) ||
    (dkim?.signatures ?? []).some((sig) => sig?.result === "pass" && aligned(sig.domain));
}

// Apply an iMIP invitation carried by the message; a bad invite never fails delivery.
// Junk mail and mail whose From is not proven never touch the calendar.
function handleInvite(store, accountId, parsed, { junk, authentication }) {
  if (!parsed.calendar || junk) return;
  const from = parsed.from?.[0]?.email;
  if (!calendarSenderTrusted(authentication, from)) return;
  try {
    applyInvitation(store, accountId, parseIcs(parsed.calendar.ics), from);
  } catch {
    // Swallowed on purpose: the mail is already filed.
  }
}

function storeMessages(store, ctx, plan, skip) {
  const { parsed, raw, mailFrom, authentication, ts } = ctx;
  return plan.map(({ email, account, decision, junk }) => {
    const base = { recipient: email, accountId: account.id };
    if (decision.discard) return { ...base, stored: false, reason: "discarded-by-rule" };
    if (skip.has(email)) return { ...base, stored: false, reason: "forwarded" };
    const rec = store.createEmail(account.id, {
      mailboxIds: decision.mailboxIds,
      keywords: decision.keywords, // unread on arrival unless a rule adds $seen
      from: parsed.from,
      to: parsed.to,
      cc: parsed.cc?.length ? parsed.cc : null,
      subject: parsed.subject,
      messageId: parsed.messageId,
      inReplyTo: parsed.inReplyTo,
      references: parsed.references,
      textBody: parsed.textBody,
      htmlBody: parsed.htmlBody,
      hasAttachment: parsed.hasAttachment,
      attachments: storeParsedAttachments(store, account.id, parsed.attachments, ts),
      size: Buffer.byteLength(String(raw ?? ""), "utf8"),
      receivedAt: ts,
      sentAt: parsed.sentAt ?? ts,
      returnPath: mailFrom ?? null,
      authentication,
      authenticationResults: authentication ? [authentication.header] : [],
    });
    handleInvite(store, account.id, parsed, { junk, authentication });
    noteUsage(store, account.id, Buffer.byteLength(String(raw ?? ""), "utf8"));
    return { ...base, stored: true, emailId: rec.id };
  });
}

// Out-of-office replies for the recipients whose copy was filed or forwarded.
// The sender is recorded before the reply is queued, so a second message cannot
// trigger a second reply; queueing is fire-and-forget and never fails delivery.
function sendVacationReplies(store, deps, plan, results, { parsed, mailFrom, ts }) {
  if (typeof deps.autoReply !== "function") return;
  plan.forEach((p, i) => {
    const r = results[i];
    if (p.junk || !r || (!r.stored && r.reason !== "forwarded")) return;
    let reply = null;
    try {
      reply = planVacationReply({ store, account: p.account, parsed, mailFrom, now: ts });
    } catch {
      return;
    }
    if (!reply) return;
    store.recordVacationReply(p.account.id, reply.to, ts);
    Promise.resolve()
      .then(() => deps.autoReply({ accountId: p.account.id, mailFrom: "", rcptTo: [reply.to], raw: reply.raw }))
      .catch(() => {});
  });
}

export function createInboundDelivery(store, deps = {}) {
  const now = deps.now ?? (() => Date.now());
  const authCtx = {
    resolver: deps.resolver ?? dns,
    authservId: normalizeAuthservId(deps.authservId ?? process.env.MAILSERVER_AUTHSERV_ID ?? "bastionary.local"),
    authenticationTimeoutMs: deps.authenticationTimeoutMs ?? 10_000,
    now,
  };

  return {
    // Is this recipient a local account we accept mail for? (RCPT TO gate.)
    canAccept(email) {
      const account = store.getAccountByEmail(email);
      if (!account) return false;
      if (overQuota(store, deps, account.id, 1)) return { reply: `452 ${MAILBOX_FULL_REPLY}` };
      return true;
    },

    // Deliver one received message to all local recipients. Returns a per-recipient
    // result so the caller can report accepted versus intentionally discarded.
    // keepCopy:false recipients are forwarded first and filed only if that fails;
    // keepCopy:true recipients are filed first, then forwarded, so a store failure
    // cannot cause a duplicate forward when the sender retries.
    deliver({ mailFrom, rcptTo, raw, remoteAddress = null, helo = null }) {
      const parsed = parseMime(raw);
      const persist = (plan, authentication, skip) => {
        const ctx = { parsed, raw, mailFrom, authentication, ts: now() };
        const run = () => storeMessages(store, ctx, plan, skip);
        const results = typeof store.transaction === "function" ? store.transaction(run) : run();
        sendVacationReplies(store, deps, plan, results, ctx);
        return results;
      };
      const finish = async (plan, authentication) => {
        const skip = new Set();
        for (const p of plan) {
          if (p.fwd && !p.fwd.keepCopy && (await maybeForward(deps, p, raw))) skip.add(p.email);
        }
        const results = persist(plan, authentication, skip);
        for (const p of plan) if (p.fwd?.keepCopy) await maybeForward(deps, p, raw);
        return results;
      };
      // Direct store-level callers have no SMTP peer identity and therefore no
      // meaningful SPF context. Real SMTP delivery always supplies remoteAddress.
      if (remoteAddress) {
        return evaluateAuthentication(authCtx, { raw, ip: remoteAddress, mailFrom, helo }, parsed)
          .then((authentication) => finish(planRecipients(store, deps, rcptTo, parsed, raw, authentication), authentication));
      }
      const plan = planRecipients(store, deps, rcptTo, parsed, raw);
      return plan.some((p) => p.fwd) ? finish(plan, null) : persist(plan, null, new Set());
    },
  };
}
