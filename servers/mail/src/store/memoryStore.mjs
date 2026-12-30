// In-memory mail store — the reference implementation of the store contract the
// JMAP handlers depend on. Every mutation bumps the per-{account,type} state
// version and appends a change_log entry, so Foo/changes is correct. The
// SQLite store (sqliteStore.mjs) implements the same contract; this one keeps
// the handlers testable with no database.
//
// Contract (all synchronous; a SQLite impl can mirror it):
//   getAccountBySubject(sub) / createAccount({id,email,oidcSubject,displayName})
//   listMailboxes(accountId) / createMailbox(accountId,{name,role,parentId})
//   createEmail(accountId, email) / getEmails(accountId, ids)
//   queryEmailIds(accountId, {filter,sort,position,limit})
//   setEmailKeywords / setEmailMailboxes / destroyEmail
//   listIdentities(accountId)
//   putSieveScript / setActiveSieveScript / listSieveScripts / getSieveScript /
//   getActiveSieveScript (ManageSieve storage; delivery applies the active one)
//   stateOf(accountId,type) / changesSince(accountId,type,sinceState,maxChanges)

import { computeChanges, decodeState, encodeState } from "../jmap/state.mjs";
import { assignThreads } from "../jmap/threading.mjs";
import { queryEmails } from "../jmap/query.mjs";
import { MailboxInvariantError } from "./errors.mjs";
import { attachmentMeta, cleanMediaType, newBlobId, referencedBlobIds } from "./blobs.mjs";
import { VACATION_DEFAULT, pickVacation } from "./vacation.mjs";

let counter = 0;
const nextId = (prefix) => `${prefix}${(++counter).toString(36)}`;

export function createMemoryStore() {
  /** accountId -> { account, mailboxes:Map, emails:Map, identities:[], versions:Map, log:[] } */
  const accts = new Map();

  const acc = (accountId) => {
    const a = accts.get(accountId);
    if (!a) throw new Error(`unknown account ${accountId}`);
    return a;
  };

  // Bump a type's version and record a change. Returns the new version.
  const bump = (a, type, objectId, change) => {
    const v = (a.versions.get(type) ?? 0) + 1;
    a.versions.set(type, v);
    a.log.push({ type, objectId, change, version: v });
    return v;
  };

  // ISO8601 duration (P[nW][nD][T[nH][nM][nS]]) -> milliseconds; unparsable -> 0.
  const durationMs = (d) => {
    const m = /^P(?:(\d+(?:\.\d+)?)W)?(?:(\d+(?:\.\d+)?)D)?(?:T(?:(\d+(?:\.\d+)?)H)?(?:(\d+(?:\.\d+)?)M)?(?:(\d+(?:\.\d+)?)S)?)?$/.exec(
      d ?? "PT0S",
    );
    if (!m) return 0;
    const [w, dy, h, mi, s] = m.slice(1).map((x) => Number(x ?? 0));
    return (((w * 7 + dy) * 24 + h) * 60 + mi) * 60000 + s * 1000;
  };

  return {
    createAccount({ id, email, oidcSubject = null, displayName = null }) {
      const account = { id: id ?? nextId("acc-"), email, oidcSubject, displayName };
      accts.set(account.id, {
        account,
        mailboxes: new Map(),
        calendars: new Map(),
        events: new Map(),
        emails: new Map(),
        identities: [],
        submissions: new Map(),
        sieve: new Map(), // name -> { content, active } (ManageSieve scripts)
        blobs: new Map(), // blobId -> { bytes, type, size, createdAt } (attachments)
        versions: new Map(),
        log: [],
      });
      return account;
    },

    getAccount(accountId) {
      return accts.has(accountId) ? { ...accts.get(accountId).account } : null;
    },

    listAccountIds() {
      return [...accts.keys()];
    },

    getAccountBySubject(sub) {
      for (const a of accts.values()) if (a.account.oidcSubject === sub) return a.account;
      return null;
    },

    // Link an account to its OIDC subject on first sign-in.
    setAccountSubject(accountId, sub) {
      const a = acc(accountId).account;
      a.oidcSubject = sub;
      return { ...a };
    },

    // Resolve an inbound recipient address to a local account: match the account's
    // primary email or any of its identity addresses (case-insensitive).
    getAccountByEmail(email) {
      const want = String(email ?? "").trim().toLowerCase();
      if (!want) return null;
      for (const a of accts.values()) {
        if ((a.account.email ?? "").toLowerCase() === want) return a.account;
        if (a.identities.some((i) => (i.email ?? "").toLowerCase() === want)) return a.account;
      }
      return null;
    },

    // Find a mailbox by role (e.g. "inbox") for an account.
    mailboxByRole(accountId, role) {
      for (const m of acc(accountId).mailboxes.values()) if (m.role === role) return { ...m };
      return null;
    },

    listMailboxes(accountId) {
      return [...acc(accountId).mailboxes.values()].map((m) => ({ ...m }));
    },

    createMailbox(accountId, { name, role = null, parentId = null }) {
      const a = acc(accountId);
      const mb = { id: nextId("mb-"), accountId, name, role, parentId };
      a.mailboxes.set(mb.id, mb);
      bump(a, "Mailbox", mb.id, "created");
      return { ...mb };
    },

    getMailbox(accountId, id) {
      const m = acc(accountId).mailboxes.get(id);
      return m ? { ...m } : null;
    },

    // Rename and/or re-parent a mailbox. Only the provided fields are touched.
    // Returns true if the mailbox exists and was updated, false if not found.
    // Enforces the store invariants regardless of caller: a sibling name (same
    // parent, same account) must be unique case-insensitively, and a parentId
    // must resolve to a mailbox IN THE SAME ACCOUNT (no cross-account parent).
    // Invariant violations throw a typed MailboxInvariantError (fail-closed) so
    // neither the handler nor a raw call can create bad state.
    updateMailbox(accountId, id, { name, parentId } = {}) {
      const a = acc(accountId);
      const m = a.mailboxes.get(id);
      if (!m) return false;
      const nextName = name !== undefined ? name : m.name;
      const nextParent = parentId !== undefined ? parentId : (m.parentId ?? null);
      if (nextParent != null && !a.mailboxes.has(nextParent)) {
        throw new MailboxInvariantError("parentNotInAccount", "parent mailbox not found in this account");
      }
      const dup = [...a.mailboxes.values()].some(
        (o) =>
          o.id !== id &&
          (o.parentId ?? null) === (nextParent ?? null) &&
          typeof o.name === "string" &&
          typeof nextName === "string" &&
          o.name.toLowerCase() === nextName.toLowerCase(),
      );
      if (dup) throw new MailboxInvariantError("duplicateName", "a sibling mailbox already has this name");
      if (name !== undefined) m.name = name;
      if (parentId !== undefined) m.parentId = parentId;
      bump(a, "Mailbox", id, "updated");
      return true;
    },

    // Count emails that reference a mailbox and child mailboxes that name it as
    // parent — callers enforce the "must be empty + childless" destroy rule.
    mailboxUsage(accountId, id) {
      const a = acc(accountId);
      let emails = 0;
      for (const e of a.emails.values()) if ((e.mailboxIds ?? []).includes(id)) emails += 1;
      let children = 0;
      for (const m of a.mailboxes.values()) if (m.parentId === id) children += 1;
      return { emails, children };
    },

    // Bytes an account holds: stored email records plus every blob (attachments
    // and uploads). Same measure as sqliteStore.accountUsage.
    accountUsage(accountId) {
      const a = accts.get(accountId);
      if (!a) return 0;
      let n = 0;
      for (const e of a.emails.values()) n += Buffer.byteLength(JSON.stringify(e), "utf8");
      for (const b of a.blobs.values()) n += b.size;
      return n;
    },

    // Destroy a user mailbox. Enforces the store invariants regardless of caller
    // (fail-closed): a system-role mailbox is never destroyable, a mailbox with
    // children is never destroyable, and a non-empty mailbox is only destroyable
    // with removeEmails=true. With removeEmails=true, every email in the mailbox
    // has the destroyed id removed from its mailboxIds (RFC 8621 §2.5); an email
    // left in NO mailbox is itself destroyed so no email dangles. All atomic.
    destroyMailbox(accountId, id, { removeEmails = false } = {}) {
      const a = acc(accountId);
      const m = a.mailboxes.get(id);
      if (!m) return false;
      if (m.role != null) throw new MailboxInvariantError("systemMailbox", "system mailbox");
      for (const other of a.mailboxes.values()) {
        if (other.parentId === id) throw new MailboxInvariantError("mailboxHasChild", "mailbox has children");
      }
      const held = [...a.emails.values()].filter((e) => (e.mailboxIds ?? []).includes(id));
      if (held.length && !removeEmails) {
        throw new MailboxInvariantError("mailboxHasEmail", "mailbox is not empty");
      }
      // Remove the id from every holding email; destroy any left with no mailbox.
      for (const e of held) {
        const remaining = (e.mailboxIds ?? []).filter((mid) => mid !== id);
        if (remaining.length === 0) {
          a.emails.delete(e.id);
          bump(a, "Email", e.id, "destroyed");
        } else {
          e.mailboxIds = remaining;
          bump(a, "Email", e.id, "updated");
        }
      }
      a.mailboxes.delete(id);
      if (held.length) this._reThread(a);
      bump(a, "Mailbox", id, "destroyed");
      return true;
    },

    createCalendar(accountId, { name, color = null, isDefault = false, timeZone = null }) {
      const a = acc(accountId);
      const cal = { id: nextId("cal-"), name, color, isDefault, timeZone };
      a.calendars.set(cal.id, cal);
      bump(a, "Calendar", cal.id, "created");
      return { ...cal };
    },

    listCalendars(accountId) {
      return [...acc(accountId).calendars.values()].map((c) => ({ ...c }));
    },

    getCalendar(accountId, id) {
      const c = acc(accountId).calendars.get(id);
      return c ? { ...c } : undefined;
    },

    updateCalendar(accountId, id, { name, color, isDefault, timeZone } = {}) {
      const a = acc(accountId);
      const c = a.calendars.get(id);
      if (!c) return false;
      if (name !== undefined) c.name = name;
      if (color !== undefined) c.color = color;
      if (isDefault !== undefined) c.isDefault = isDefault;
      if (timeZone !== undefined) c.timeZone = timeZone;
      bump(a, "Calendar", id, "updated");
      return true;
    },

    destroyCalendar(accountId, id) {
      const a = acc(accountId);
      if (!a.calendars.has(id)) return false;
      if (a.events) {
        for (const e of [...a.events.values()]) {
          if (e.calendarId !== id) continue;
          a.events.delete(e.id);
          bump(a, "CalendarEvent", e.id, "destroyed");
        }
      }
      a.calendars.delete(id);
      bump(a, "Calendar", id, "destroyed");
      return true;
    },

    createEvent(accountId, fields) {
      const a = acc(accountId);
      if (!a.calendars.has(fields.calendarId)) throw new Error("calendar not found");
      const ev = {
        id: nextId("ev"),
        calendarId: fields.calendarId,
        uid: fields.uid ?? null,
        title: fields.title ?? null,
        start: fields.start,
        duration: fields.duration ?? "PT0S",
        timeZone: fields.timeZone ?? null,
        participants: fields.participants ?? {},
        status: fields.status ?? null,
        location: fields.location ?? null,
        description: fields.description ?? null,
        sequence: fields.sequence ?? 0,
      };
      a.events.set(ev.id, ev);
      bump(a, "CalendarEvent", ev.id, "created");
      return { ...ev };
    },

    getEvents(accountId, ids) {
      const a = acc(accountId);
      return ids.map((id) => a.events.get(id)).filter(Boolean).map((e) => ({ ...e }));
    },

    queryEventIds(accountId, { calendarIds, after, before } = {}) {
      const a = acc(accountId);
      const afterMs = after != null ? Date.parse(after) : null;
      const beforeMs = before != null ? Date.parse(before) : null;
      const rows = [];
      for (const e of a.events.values()) {
        if (calendarIds && !calendarIds.includes(e.calendarId)) continue;
        const startMs = Date.parse(e.start);
        if (afterMs != null && !(startMs + durationMs(e.duration) > afterMs)) continue;
        if (beforeMs != null && !(startMs < beforeMs)) continue;
        rows.push({ id: e.id, startMs });
      }
      rows.sort((x, y) => x.startMs - y.startMs);
      const ids = rows.map((r) => r.id);
      return { ids, total: ids.length };
    },

    updateEvent(accountId, id, fields = {}) {
      const a = acc(accountId);
      const e = a.events.get(id);
      if (!e) return false;
      const MUTABLE = ["uid", "title", "start", "duration", "timeZone", "participants", "status", "location", "description", "sequence"];
      for (const k of MUTABLE) if (fields[k] !== undefined) e[k] = fields[k];
      bump(a, "CalendarEvent", id, "updated");
      return true;
    },

    destroyEvent(accountId, id) {
      const a = acc(accountId);
      if (!a.events.delete(id)) return false;
      bump(a, "CalendarEvent", id, "destroyed");
      return true;
    },

    createEmail(accountId, email) {
      const a = acc(accountId);
      const id = email.id ?? nextId("em-");
      const textBody = email.textBody ?? null;
      const htmlBody = email.htmlBody ?? null;
      const rec = {
        id,
        mailboxIds: email.mailboxIds ?? [],
        keywords: email.keywords ?? [],
        sender: email.sender ?? null,
        from: email.from ?? [],
        to: email.to ?? [],
        cc: email.cc ?? null,
        bcc: email.bcc ?? null,
        replyTo: email.replyTo ?? null,
        subject: email.subject ?? null,
        // Display preview, raw case. Derived from the body when not supplied
        // (first 256 chars of text, else stripped html). Search lowercases it.
        preview:
          email.preview ??
          (textBody ? textBody.slice(0, 256) : htmlBody ? htmlBody.replace(/<[^>]+>/g, " ").trim().slice(0, 256) : ""),
        textBody,
        htmlBody,
        messageId: email.messageId ?? null,
        inReplyTo: email.inReplyTo ?? null,
        references: email.references ?? [],
        receivedAt: email.receivedAt ?? 0, // epoch ms internally; emitted as ISO by handlers
        sentAt: email.sentAt ?? email.receivedAt ?? 0,
        size: email.size ?? (textBody ? Buffer.byteLength(textBody) : 0),
        hasAttachment: !!email.hasAttachment || (email.attachments?.length ?? 0) > 0,
        attachments: (email.attachments ?? []).map(attachmentMeta),
        blobId: email.blobId ?? null,
        returnPath: email.returnPath ?? null,
        authentication: email.authentication ?? null,
        authenticationResults: email.authenticationResults ?? [],
      };
      a.emails.set(id, rec);
      this._reThread(a);
      bump(a, "Email", id, "created");
      return { ...rec, threadId: rec.threadId };
    },

    getEmails(accountId, ids) {
      const a = acc(accountId);
      return ids.map((id) => a.emails.get(id)).filter(Boolean).map((e) => ({ ...e }));
    },

    queryEmailIds(accountId, q) {
      return queryEmails([...acc(accountId).emails.values()], q);
    },

    setEmailKeywords(accountId, id, keywords) {
      const a = acc(accountId);
      const e = a.emails.get(id);
      if (!e) return false;
      e.keywords = [...keywords];
      bump(a, "Email", id, "updated");
      return true;
    },

    setEmailMailboxes(accountId, id, mailboxIds) {
      const a = acc(accountId);
      const e = a.emails.get(id);
      if (!e) return false;
      e.mailboxIds = [...mailboxIds];
      bump(a, "Email", id, "updated");
      return true;
    },

    // Replace content fields on an existing email (draft autosave / edit). Only the
    // provided keys are touched; preview + size re-derive from the body when it changes.
    updateEmailContent(accountId, id, fields) {
      const a = acc(accountId);
      const e = a.emails.get(id);
      if (!e) return false;
      const CONTENT = ["subject", "from", "to", "cc", "bcc", "sender", "replyTo", "textBody", "htmlBody", "hasAttachment", "messageId", "inReplyTo", "references", "sentAt", "receivedAt"];
      let bodyChanged = false;
      for (const k of CONTENT) {
        if (fields[k] !== undefined) {
          e[k] = fields[k];
          if (k === "textBody" || k === "htmlBody") bodyChanged = true;
        }
      }
      if (fields.attachments !== undefined) {
        e.attachments = (fields.attachments ?? []).map(attachmentMeta);
        e.hasAttachment = e.attachments.length > 0;
      }
      if (bodyChanged) {
        e.preview = e.textBody
          ? e.textBody.slice(0, 256)
          : e.htmlBody
            ? e.htmlBody.replace(/<[^>]+>/g, " ").trim().slice(0, 256)
            : "";
        e.size = e.textBody ? Buffer.byteLength(e.textBody) : e.size;
      }
      this._reThread(a);
      bump(a, "Email", id, "updated");
      return true;
    },

    destroyEmail(accountId, id) {
      const a = acc(accountId);
      if (!a.emails.delete(id)) return false;
      bump(a, "Email", id, "destroyed");
      return true;
    },

    // Blobs (attachments). See store/blobs.mjs for the lifetime rules.
    putBlob(accountId, { bytes, type, now = Date.now() }) {
      const a = acc(accountId);
      const data = Buffer.from(bytes);
      const blob = { blobId: newBlobId(), type: cleanMediaType(type), size: data.length };
      a.blobs.set(blob.blobId, { bytes: data, type: blob.type, size: blob.size, createdAt: now });
      return blob;
    },

    getBlob(accountId, blobId) {
      const b = accts.get(accountId)?.blobs.get(String(blobId));
      return b ? { bytes: Buffer.from(b.bytes), type: b.type, size: b.size } : null;
    },

    // Remove blobs no email refers to that were stored before `before` (epoch ms).
    sweepBlobs(before) {
      let removed = 0;
      for (const a of accts.values()) {
        const used = referencedBlobIds(a.emails.values());
        for (const [blobId, b] of a.blobs) {
          if (b.createdAt < before && !used.has(blobId)) { a.blobs.delete(blobId); removed++; }
        }
      }
      return removed;
    },

    listIdentities(accountId) {
      return acc(accountId).identities.map((i) => ({ ...i }));
    },

    addIdentity(accountId, { email, name = null, replyTo = null, bcc = null, textSignature = "", htmlSignature = "" }) {
      const a = acc(accountId);
      const idn = { id: nextId("id-"), accountId, email, name, replyTo, bcc, textSignature, htmlSignature, mayDelete: true };
      a.identities.push(idn);
      bump(a, "Identity", idn.id, "created");
      return { ...idn };
    },

    getIdentity(accountId, id) {
      const idn = acc(accountId).identities.find((i) => i.id === id);
      return idn ? { ...idn } : null;
    },

    // Patch mutable Identity fields (RFC 8621 §6). Only the provided keys are
    // touched; the immutable `id`/`email`/`mayDelete` are never mutated here.
    // Returns true when the identity exists (and was updated), false otherwise.
    updateIdentity(accountId, id, fields) {
      const a = acc(accountId);
      const idn = a.identities.find((i) => i.id === id);
      if (!idn) return false;
      const MUTABLE = ["name", "replyTo", "bcc", "textSignature", "htmlSignature"];
      for (const k of MUTABLE) {
        if (fields[k] !== undefined) idn[k] = fields[k];
      }
      bump(a, "Identity", id, "updated");
      return true;
    },

    createSubmission(accountId, submission) {
      const a = acc(accountId);
      const id = submission.id ?? nextId("sub-");
      const rec = { ...submission, id };
      a.submissions.set(id, rec);
      bump(a, "EmailSubmission", id, "created");
      return { ...rec };
    },

    getSubmissions(accountId, ids) {
      const a = acc(accountId);
      const all = ids == null ? [...a.submissions.values()] : ids.map((id) => a.submissions.get(id)).filter(Boolean);
      return all.map((s) => ({ ...s }));
    },

    // ── Sieve scripts (ManageSieve storage; delivery applies the active one) ──

    putSieveScript(accountId, name, content) {
      const a = acc(accountId);
      const existing = a.sieve.get(name);
      a.sieve.set(name, { content, active: existing?.active ?? false });
    },

    setActiveSieveScript(accountId, name) {
      const a = acc(accountId);
      if (name == null || name === "") {
        for (const s of a.sieve.values()) s.active = false;
        return true;
      }
      if (!a.sieve.has(name)) return false;
      for (const [n, s] of a.sieve) s.active = n === name;
      return true;
    },

    listSieveScripts(accountId) {
      return [...acc(accountId).sieve.entries()]
        .map(([name, s]) => ({ name, active: !!s.active }))
        .sort((x, y) => x.name.localeCompare(y.name));
    },

    getSieveScript(accountId, name) {
      return acc(accountId).sieve.get(name)?.content ?? null;
    },

    // Delivery path calls this defensively — never throws for unknown accounts.
    getActiveSieveScript(accountId) {
      const a = accts.get(accountId);
      if (!a?.sieve) return null;
      for (const s of a.sieve.values()) if (s.active) return s.content;
      return null;
    },

    setForwarding(accountId, { address, keepCopy = true, verified = false }) {
      const a = acc(accountId);
      a.forwarding = { address: String(address).trim(), keepCopy: Boolean(keepCopy), verified: Boolean(verified) };
      bump(a, "Forwarding", "fwd", "updated");
    },

    getForwarding(accountId) {
      const f = acc(accountId).forwarding;
      return f ? { ...f } : null;
    },

    clearForwarding(accountId) {
      const a = acc(accountId);
      a.forwarding = null;
      bump(a, "Forwarding", "fwd", "updated");
    },

    // Out-of-office (JMAP VacationResponse, RFC 8621 §8). A new response clears the
    // record of who was already answered, so everyone hears the new message once.
    getVacationResponse(accountId) {
      return { ...VACATION_DEFAULT, ...(acc(accountId).vacation ?? {}) };
    },

    setVacationResponse(accountId, vacation) {
      const a = acc(accountId);
      a.vacation = pickVacation(vacation);
      a.vacationReplies = new Map();
      bump(a, "VacationResponse", "singleton", "updated");
    },

    vacationRepliedAt(accountId, address) {
      return acc(accountId).vacationReplies?.get(String(address).toLowerCase());
    },

    recordVacationReply(accountId, address, ts) {
      const a = acc(accountId);
      a.vacationReplies ??= new Map();
      a.vacationReplies.set(String(address).toLowerCase(), ts);
    },

    stateOf(accountId, type) {
      return encodeState(acc(accountId).versions.get(type) ?? 0);
    },

    changesSince(accountId, type, sinceState, maxChanges) {
      const a = acc(accountId);
      const current = a.versions.get(type) ?? 0;
      const since = decodeState(sinceState);
      if (since === null || since > current) return null; // cannotCalculateChanges → resync
      const rows = a.log
        .filter((r) => r.type === type && r.version > since)
        .sort((x, y) => x.version - y.version);
      return computeChanges(rows, current, maxChanges);
    },

    // Recompute threadIds after an email set changes the graph (kept simple:
    // reassign all; fine for the memory store — SQLite store will do incremental).
    _reThread(a) {
      const emails = [...a.emails.values()];
      const map = assignThreads(emails);
      for (const e of emails) e.threadId = map.get(e.id);
    },
  };
}
