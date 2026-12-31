// JMAP EmailSubmission/get + EmailSubmission/set (RFC 8621 §7).

import { jmapError } from "../dispatch.mjs";
import { buildMime } from "../../mime/build.mjs";
import { acctOf, toIso } from "../common.mjs";
import { createRateLimiter } from "../../inbound/rateLimit.mjs";

// Outbound caps, so a stolen or abused account cannot turn the server into a spam
// source. Every recipient counts once against the hourly and the daily budget.
// sendLimits: { maxRecipientsPerMessage, perHour, perDay }; 0 or absent = no cap.
export function createSendGate(sendLimits, now) {
  const limits = sendLimits ?? {};
  const bucket = (perWindow, seconds) => (perWindow > 0
    ? createRateLimiter({ capacity: perWindow, refillPerSecond: perWindow / seconds, now })
    : null);
  const hourly = bucket(limits.perHour ?? 0, 3600);
  const daily = bucket(limits.perDay ?? 0, 86400);
  return (accountId, recipients) => {
    if (limits.maxRecipientsPerMessage > 0 && recipients > limits.maxRecipientsPerMessage) {
      return `A message may have at most ${limits.maxRecipientsPerMessage} recipients.`;
    }
    if (daily && !daily.take(accountId, recipients).ok) return "The daily sending limit for this account is reached.";
    if (hourly && !hourly.take(accountId, recipients).ok) return "The hourly sending limit for this account is reached.";
    return null;
  };
}

export function createSubmissionHandlers(store, shared = {}) {
  const { transport, applyEmailUpdate, newMessageId, now, HOLD_UNTIL_PARAM, sendLimits = null } = shared;
  // One gate per server, shared with calendar invitations (shared.sendGate).
  const sendRefusal = shared.sendGate ?? createSendGate(sendLimits, () => (now ? now() : Date.now()));

  return {
    "EmailSubmission/get": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const recs = store.getSubmissions(accountId, args.ids ?? null);
      const found = new Set(recs.map((s) => s.id));
      return {
        accountId,
        state: store.stateOf(accountId, "EmailSubmission"),
        list: recs,
        notFound: Array.isArray(args.ids) ? args.ids.filter((id) => !found.has(id)) : [],
      };
    },

    // Send a stored Email: build its MIME, hand it to the transport, record the
    // submission, then apply onSuccessUpdateEmail (typically Drafts->Sent + $seen).
    "EmailSubmission/set": async (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = store.stateOf(accountId, "EmailSubmission");
      if (args.ifInState != null && args.ifInState !== oldState) throw jmapError("stateMismatch");

      const created = {};
      const notCreated = {};
      const successEmailUpdates = { ...(args.onSuccessUpdateEmail ?? {}) };
      const successEmailDestroys = [...(args.onSuccessDestroyEmail ?? [])];
      // Map a creation's onSuccess "#<creationId>" ref to the real emailId.
      const remapKey = (k, creationId, emailId) => (k === `#${creationId}` ? emailId : k);

      for (const [creationId, props] of Object.entries(args.create ?? {})) {
        const emailId = props.emailId;
        const email = store.getEmails(accountId, [emailId])[0];
        if (!email) { notCreated[creationId] = { type: "invalidProperties", properties: ["emailId"], detail: "emailId not found" }; continue; }
        if (!transport) { notCreated[creationId] = { type: "forbiddenToSend", detail: "No outbound mail transport is configured on this server yet." }; continue; }

        const envelope = props.envelope ?? {};
        const identity =
          typeof props.identityId === "string"
            ? store.listIdentities(accountId).find((candidate) => candidate.id === props.identityId)
            : null;
        if (!identity) {
          notCreated[creationId] = {
            type: "invalidProperties",
            properties: ["identityId"],
            detail: "identityId is not owned by this account",
          };
          continue;
        }
        const normalizeAddress = (value) => String(value ?? "").trim().toLowerCase();
        const identityAddress = normalizeAddress(identity.email);
        const headerFrom = normalizeAddress(email.from?.[0]?.email);
        const requestedMailFrom = normalizeAddress(envelope.mailFrom?.email ?? identity.email);
        if (!identityAddress || headerFrom !== identityAddress || requestedMailFrom !== identityAddress) {
          notCreated[creationId] = {
            type: "invalidProperties",
            properties: ["identityId", "emailId", "envelope"],
            detail: "sender must match an identity owned by this account",
          };
          continue;
        }
        const mailFrom = identity.email;
        const rcptTo = (envelope.rcptTo ?? (email.to ?? []).map((a) => ({ email: a.email }))).map((r) => r.email);
        // Recipients are client-controlled and flow into SMTP RCPT TO command
        // lines. Reject any that carry CR/LF/NUL/control/non-ASCII chars (SMTP
        // command injection / envelope smuggling) before we attempt delivery.
        const illegalRcpt = rcptTo.some((r) => typeof r !== "string" || r.length === 0 || /[^\x21-\x7e]/.test(r));
        if (!rcptTo.length || illegalRcpt) {
          notCreated[creationId] = {
            type: "invalidProperties",
            properties: ["envelope", "emailId"],
            detail: "envelope recipients must be valid addresses (no control characters)",
          };
          continue;
        }
        const refusal = sendRefusal(accountId, rcptTo.length);
        if (refusal) {
          // RFC 8621 §7.5: tooManyRecipients for the per-message cap, else a rate refusal.
          notCreated[creationId] = refusal.startsWith("A message")
            ? { type: "tooManyRecipients", maxRecipients: sendLimits.maxRecipientsPerMessage, detail: refusal }
            : { type: "rateLimit", detail: refusal };
          continue;
        }
        const holdUntil = envelope.mailFrom?.parameters?.[HOLD_UNTIL_PARAM] ?? null;
        const sendAt = holdUntil ?? toIso(email.sentAt ?? now());

        try {
          let deliveryStatus = {};
          let undoStatus = "final";
          if (holdUntil && Date.parse(holdUntil) > now()) {
            // Server-held future release: accepted + queued, not sent now. (No
            // persistent scheduler yet — honest "queued", not a fake delivery.)
            undoStatus = "pending";
            for (const r of rcptTo) deliveryStatus[r] = { delivered: "queued" };
          } else {
            const raw = buildMime(email, { getBlob: (id) => store.getBlob?.(accountId, id) ?? null });
            const res = await transport.send({ mailFrom, rcptTo, raw });
            for (const r of rcptTo) deliveryStatus[r] = { delivered: "yes", smtpReply: res.text };
          }
          const sub = store.createSubmission(accountId, {
            identityId: props.identityId ?? null,
            emailId,
            threadId: email.threadId ?? null,
            envelope: { mailFrom: { email: mailFrom }, rcptTo: rcptTo.map((email) => ({ email })) },
            sendAt,
            undoStatus,
            deliveryStatus,
          });
          created[creationId] = { id: sub.id, sendAt, undoStatus, deliveryStatus };

          // Rewrite onSuccess maps that reference this creation id.
          for (const k of Object.keys(successEmailUpdates)) {
            const nk = remapKey(k, creationId, emailId);
            if (nk !== k) { successEmailUpdates[nk] = successEmailUpdates[k]; delete successEmailUpdates[k]; }
          }
          for (let i = 0; i < successEmailDestroys.length; i++) {
            successEmailDestroys[i] = remapKey(successEmailDestroys[i], creationId, emailId);
          }
        } catch (err) {
          notCreated[creationId] = { type: "smtpProtocolError", detail: err instanceof Error ? err.message : String(err) };
        }
      }

      // onSuccessUpdateEmail / onSuccessDestroyEmail — implicit Email/set.
      const updatedEmails = {};
      if (Object.keys(created).length) {
        for (const [id, patch] of Object.entries(successEmailUpdates)) {
          if (applyEmailUpdate(accountId, id, patch)) updatedEmails[id] = null;
        }
        for (const id of successEmailDestroys) store.destroyEmail(accountId, id);
      }

      return {
        accountId,
        oldState,
        newState: store.stateOf(accountId, "EmailSubmission"),
        created: Object.keys(created).length ? created : null,
        updated: null,
        destroyed: null,
        notCreated: Object.keys(notCreated).length ? notCreated : null,
        notUpdated: null,
        notDestroyed: null,
      };
    },
  };
}
