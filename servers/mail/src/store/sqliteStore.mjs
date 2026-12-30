// Durable SQLite-backed store — the persistent implementation of the SAME store
// contract as memoryStore.mjs, so it drops in behind the JMAP handlers with zero
// changes. Uses Node's built-in `node:sqlite` (DatabaseSync) — no native dep to
// install. Rows are persisted as JSON documents; the query/threading/changes logic
// reuses the same pure cores as the in-memory store, so behavior is identical and
// mail survives a process restart. (A normalized schema + content-addressed blob
// store are later optimizations; this is the durable foundation.)

import { DatabaseSync } from "node:sqlite";
import { computeChanges, decodeState, encodeState } from "../jmap/state.mjs";
import { assignThreads } from "../jmap/threading.mjs";
import { queryEmails } from "../jmap/query.mjs";
import { MailboxInvariantError } from "./errors.mjs";
import { SCHEMA } from "./sqliteSchema.mjs";
import { VACATION_DEFAULT, pickVacation } from "./vacation.mjs";
import { attachmentMeta, cleanMediaType, newBlobId, referencedBlobIds } from "./blobs.mjs";
import { eventRange, newEvent, patchEvent } from "./events.mjs";


// entity: mailbox
export function createSqliteStore(path = ":memory:") {
  const db = new DatabaseSync(path);
  // FULL sync makes a reported commit durable across an OS/power failure; WAL
  // permits readers during delivery. Busy timeout lets independent workers
  // serialize short BEGIN IMMEDIATE delivery transactions instead of racing.
  db.exec("PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL; PRAGMA foreign_keys = ON; PRAGMA busy_timeout = 5000;");
  db.exec(SCHEMA);
  db.prepare("INSERT OR IGNORE INTO meta(key,value) VALUES('idseq','0')").run();

  let transactionDepth = 0;
  const transaction = (fn) => {
    if (transactionDepth > 0) {
      transactionDepth++;
      try { return fn(); } finally { transactionDepth--; }
    }
    db.exec("BEGIN IMMEDIATE");
    transactionDepth = 1;
    try {
      const result = fn();
      db.exec("COMMIT");
      return result;
    } catch (error) {
      try { db.exec("ROLLBACK"); } catch {}
      throw error;
    } finally {
      transactionDepth = 0;
    }
  };

  // Allocate from the database, not a per-process cache. UPDATE ... RETURNING is
  // atomic across multiple store instances and rolls back with the mutation.
  const nextId = (prefix) => {
    const row = db.prepare("UPDATE meta SET value=CAST(value AS INTEGER)+1 WHERE key='idseq' RETURNING value").get();
    const sequence = Number(row.value);
    return `${prefix}${sequence.toString(36)}`;
  };

  const ins = {
    account: db.prepare("INSERT INTO accounts(id,email,oidc_subject,data) VALUES(?,?,?,?)"),
    mailbox: db.prepare("INSERT INTO mailboxes(id,account_id,data) VALUES(?,?,?)"),
    email: db.prepare("INSERT INTO emails(id,account_id,data) VALUES(?,?,?)"),
    identity: db.prepare("INSERT INTO identities(id,account_id,data) VALUES(?,?,?)"),
    submission: db.prepare("INSERT INTO submissions(id,account_id,data) VALUES(?,?,?)"),
  };
  const upEmail = db.prepare("UPDATE emails SET data=? WHERE id=? AND account_id=?");
  const delEmail = db.prepare("DELETE FROM emails WHERE id=? AND account_id=?");
  const insBlob = db.prepare("INSERT INTO blobs(account_id,id,type,size,data,created_at) VALUES(?,?,?,?,?,?)");
  const selBlob = db.prepare("SELECT type,size,data FROM blobs WHERE account_id=? AND id=?");
  const delBlob = db.prepare("DELETE FROM blobs WHERE account_id=? AND id=?");
  const upMailbox = db.prepare("UPDATE mailboxes SET data=? WHERE id=? AND account_id=?");
  const delMailbox = db.prepare("DELETE FROM mailboxes WHERE id=? AND account_id=?");
  const insCalendar = db.prepare("INSERT INTO calendars(account_id,id,name,color,is_default,time_zone,created_at) VALUES(?,?,?,?,?,?,?)");
  const upCalendar = db.prepare("UPDATE calendars SET name=?, color=?, is_default=?, time_zone=? WHERE id=? AND account_id=?");
  const delCalendar = db.prepare("DELETE FROM calendars WHERE id=? AND account_id=?");
  const selCalendarEventIds = db.prepare("SELECT id FROM calendar_events WHERE calendar_id=? AND account_id=?");
  const delCalendarEvents = db.prepare("DELETE FROM calendar_events WHERE calendar_id=? AND account_id=?");
  const insEvent = db.prepare("INSERT INTO calendar_events(account_id,id,calendar_id,uid,start_ms,end_ms,json) VALUES(?,?,?,?,?,?,?)");
  const upEvent = db.prepare("UPDATE calendar_events SET uid=?, start_ms=?, end_ms=?, json=? WHERE id=? AND account_id=?");
  const delEvent = db.prepare("DELETE FROM calendar_events WHERE id=? AND account_id=?");
  const selEvent = db.prepare("SELECT json FROM calendar_events WHERE id=? AND account_id=?");
  const calendarFromRow = (r) => ({
    id: r.id,
    name: r.name,
    color: r.color,
    isDefault: r.is_default === 1,
    timeZone: r.time_zone,
  });

  const accountRow = (accountId) => db.prepare("SELECT data FROM accounts WHERE id=?").get(accountId);
  const requireAccount = (accountId) => {
    if (!accountRow(accountId)) throw new Error(`unknown account ${accountId}`);
  };
  const loadEmails = (accountId) =>
    db.prepare("SELECT data FROM emails WHERE account_id=?").all(accountId).map((r) => JSON.parse(r.data));
  const getEmail = (accountId, id) => {
    const r = db.prepare("SELECT data FROM emails WHERE id=? AND account_id=?").get(id, accountId);
    return r ? JSON.parse(r.data) : null;
  };

  const bump = (accountId, type, objectId, change) => {
    const v = db.prepare(
      "INSERT INTO versions(account_id,type,version) VALUES(?,?,1) " +
      "ON CONFLICT(account_id,type) DO UPDATE SET version=versions.version+1 RETURNING version",
    ).get(accountId, type).version;
    db.prepare("INSERT INTO change_log(account_id,type,object_id,change,version) VALUES(?,?,?,?,?)").run(accountId, type, objectId, change, v);
    return v;
  };

  // Recompute threadIds for the account after the email graph changes (parity with
  // memoryStore._reThread: reassign all — fine at this scale).
  const reThread = (accountId) => {
    const emails = loadEmails(accountId);
    const map = assignThreads(emails);
    for (const e of emails) {
      if (e.threadId !== map.get(e.id)) {
        e.threadId = map.get(e.id);
        upEmail.run(JSON.stringify(e), e.id, accountId);
      } else {
        e.threadId = map.get(e.id);
      }
    }
  };

  return {
    // Delivery uses this to make all recipients accepted in one SMTP transaction
    // commit together. Public mutation methods are safely re-entrant inside it.
    transaction(fn) {
      if (typeof fn !== "function") throw new TypeError("transaction requires a function");
      return transaction(fn);
    },

    createAccount({ id, email, oidcSubject = null, displayName = null }) {
      return transaction(() => {
        const account = { id: id ?? nextId("acc-"), email, oidcSubject, displayName };
        ins.account.run(account.id, email ?? null, oidcSubject ?? null, JSON.stringify(account));
        return account;
      });
    },

    getAccount(accountId) {
      const r = accountRow(accountId);
      return r ? JSON.parse(r.data) : null;
    },

    listAccountIds() {
      return db.prepare("SELECT id FROM accounts ORDER BY id").all().map((r) => r.id);
    },

    getAccountBySubject(sub) {
      const r = db.prepare("SELECT data FROM accounts WHERE oidc_subject=?").get(sub);
      return r ? JSON.parse(r.data) : null;
    },

    // Link an account to its OIDC subject on first sign-in.
    setAccountSubject(accountId, sub) {
      return transaction(() => {
        const account = this.getAccount(accountId);
        if (!account) throw new Error(`no account ${accountId}`);
        account.oidcSubject = sub;
        db.prepare("UPDATE accounts SET oidc_subject=?, data=? WHERE id=?").run(sub, JSON.stringify(account), accountId);
        return account;
      });
    },

    getAccountByEmail(email) {
      const want = String(email ?? "").trim().toLowerCase();
      if (!want) return null;
      const direct = db.prepare("SELECT data FROM accounts WHERE lower(email)=?").get(want);
      if (direct) return JSON.parse(direct.data);
      for (const row of db.prepare("SELECT account_id,data FROM identities").all()) {
        if ((JSON.parse(row.data).email ?? "").toLowerCase() === want) return this.getAccount(row.account_id);
      }
      return null;
    },

    listMailboxes(accountId) {
      return db.prepare("SELECT data FROM mailboxes WHERE account_id=?").all(accountId).map((r) => JSON.parse(r.data));
    },

    createMailbox(accountId, { name, role = null, parentId = null }) {
      return transaction(() => {
        requireAccount(accountId);
        const mb = { id: nextId("mb-"), accountId, name, role, parentId };
        ins.mailbox.run(mb.id, accountId, JSON.stringify(mb));
        bump(accountId, "Mailbox", mb.id, "created");
        return { ...mb };
      });
    },

    mailboxByRole(accountId, role) {
      return this.listMailboxes(accountId).find((m) => m.role === role) ?? null;
    },

    getMailbox(accountId, id) {
      const r = db.prepare("SELECT data FROM mailboxes WHERE id=? AND account_id=?").get(id, accountId);
      return r ? JSON.parse(r.data) : null;
    },

    // Rename and/or re-parent a mailbox. Only the provided fields are touched.
    // Enforces the store invariants regardless of caller (parity with memoryStore):
    // a sibling name (same parent, same account) must be unique case-insensitively,
    // and a parentId must resolve to a mailbox IN THE SAME ACCOUNT. Violations
    // throw MailboxInvariantError (fail-closed).
    updateMailbox(accountId, id, { name, parentId } = {}) {
      return transaction(() => {
        const cur = this.getMailbox(accountId, id);
        if (!cur) return false;
        const nextName = name !== undefined ? name : cur.name;
        const nextParent = parentId !== undefined ? parentId : (cur.parentId ?? null);
        const siblings = this.listMailboxes(accountId);
        if (nextParent != null && !siblings.some((m) => m.id === nextParent)) {
          throw new MailboxInvariantError("parentNotInAccount", "parent mailbox not found in this account");
        }
        const dup = siblings.some(
          (o) =>
            o.id !== id &&
            (o.parentId ?? null) === (nextParent ?? null) &&
            typeof o.name === "string" &&
            typeof nextName === "string" &&
            o.name.toLowerCase() === nextName.toLowerCase(),
        );
        if (dup) throw new MailboxInvariantError("duplicateName", "a sibling mailbox already has this name");
        if (name !== undefined) cur.name = name;
        if (parentId !== undefined) cur.parentId = parentId;
        upMailbox.run(JSON.stringify(cur), id, accountId);
        bump(accountId, "Mailbox", id, "updated");
        return true;
      });
    },

    // Count emails that reference a mailbox and child mailboxes that name it as
    // parent — callers enforce the "must be empty + childless" destroy rule.
    mailboxUsage(accountId, id) {
      let emails = 0;
      for (const row of db.prepare("SELECT data FROM emails WHERE account_id=?").all(accountId)) {
        if ((JSON.parse(row.data).mailboxIds ?? []).includes(id)) emails += 1;
      }
      let children = 0;
      for (const m of this.listMailboxes(accountId)) if (m.parentId === id) children += 1;
      return { emails, children };
    },

    // Bytes an account holds: stored email records plus every blob (attachments
    // and uploads). This is what the account quota is measured against.
    accountUsage(accountId) {
      const e = db.prepare("SELECT COALESCE(SUM(LENGTH(CAST(data AS BLOB))),0) AS n FROM emails WHERE account_id=?").get(accountId);
      const b = db.prepare("SELECT COALESCE(SUM(size),0) AS n FROM blobs WHERE account_id=?").get(accountId);
      return Number(e?.n ?? 0) + Number(b?.n ?? 0);
    },

    // Destroy a user mailbox. Enforces the store invariants regardless of caller
    // (parity with memoryStore, fail-closed): a system-role mailbox is never
    // destroyable, a mailbox with children is never destroyable, and a non-empty
    // mailbox is only destroyable with removeEmails=true — which then removes the
    // destroyed id from every holding email's mailboxIds and destroys any email
    // thereby left in no mailbox (RFC 8621 §2.5). All in one transaction.
    destroyMailbox(accountId, id, { removeEmails = false } = {}) {
      return transaction(() => {
        const m = this.getMailbox(accountId, id);
        if (!m) return false;
        if (m.role != null) throw new MailboxInvariantError("systemMailbox", "system mailbox");
        if (this.listMailboxes(accountId).some((o) => o.parentId === id)) {
          throw new MailboxInvariantError("mailboxHasChild", "mailbox has children");
        }
        const held = loadEmails(accountId).filter((e) => (e.mailboxIds ?? []).includes(id));
        if (held.length && !removeEmails) {
          throw new MailboxInvariantError("mailboxHasEmail", "mailbox is not empty");
        }
        for (const e of held) {
          const remaining = (e.mailboxIds ?? []).filter((mid) => mid !== id);
          if (remaining.length === 0) {
            delEmail.run(e.id, accountId);
            bump(accountId, "Email", e.id, "destroyed");
          } else {
            e.mailboxIds = remaining;
            upEmail.run(JSON.stringify(e), e.id, accountId);
            bump(accountId, "Email", e.id, "updated");
          }
        }
        delMailbox.run(id, accountId);
        if (held.length) reThread(accountId);
        bump(accountId, "Mailbox", id, "destroyed");
        return true;
      });
    },

    listCalendars(accountId) {
      return db.prepare("SELECT * FROM calendars WHERE account_id=?").all(accountId).map(calendarFromRow);
    },

    createCalendar(accountId, { name, color = null, isDefault = false, timeZone = null }) {
      return transaction(() => {
        requireAccount(accountId);
        const cal = { id: nextId("cal-"), name, color, isDefault: !!isDefault, timeZone };
        insCalendar.run(accountId, cal.id, name, color, cal.isDefault ? 1 : 0, timeZone, Date.now());
        bump(accountId, "Calendar", cal.id, "created");
        return { ...cal };
      });
    },

    getCalendar(accountId, id) {
      const r = db.prepare("SELECT * FROM calendars WHERE id=? AND account_id=?").get(id, accountId);
      return r ? calendarFromRow(r) : undefined;
    },

    updateCalendar(accountId, id, { name, color, isDefault, timeZone } = {}) {
      return transaction(() => {
        const cur = this.getCalendar(accountId, id);
        if (!cur) return false;
        if (name !== undefined) cur.name = name;
        if (color !== undefined) cur.color = color;
        if (isDefault !== undefined) cur.isDefault = !!isDefault;
        if (timeZone !== undefined) cur.timeZone = timeZone;
        upCalendar.run(cur.name, cur.color, cur.isDefault ? 1 : 0, cur.timeZone, id, accountId);
        bump(accountId, "Calendar", id, "updated");
        return true;
      });
    },

    destroyCalendar(accountId, id) {
      return transaction(() => {
        const cal = this.getCalendar(accountId, id);
        if (!cal) return false;
        for (const row of selCalendarEventIds.all(id, accountId)) {
          bump(accountId, "CalendarEvent", row.id, "destroyed");
        }
        delCalendarEvents.run(id, accountId);
        delCalendar.run(id, accountId);
        bump(accountId, "Calendar", id, "destroyed");
        return true;
      });
    },

    createEvent(accountId, fields) {
      return transaction(() => {
        requireAccount(accountId);
        if (!this.getCalendar(accountId, fields.calendarId)) throw new Error("calendar not found");
        const ev = newEvent(nextId("ev"), fields);
        const { startMs, endMs } = eventRange(ev);
        insEvent.run(accountId, ev.id, ev.calendarId, ev.uid ?? ev.id, startMs, endMs, JSON.stringify(ev));
        bump(accountId, "CalendarEvent", ev.id, "created");
        return { ...ev };
      });
    },

    getEvents(accountId, ids) {
      return ids
        .map((id) => selEvent.get(id, accountId))
        .filter(Boolean)
        .map((r) => JSON.parse(r.json));
    },

    queryEventIds(accountId, { calendarIds, after, before } = {}) {
      const where = ["account_id=?"];
      const params = [accountId];
      if (calendarIds) {
        if (calendarIds.length === 0) return { ids: [], total: 0 };
        where.push(`calendar_id IN (${calendarIds.map(() => "?").join(",")})`);
        params.push(...calendarIds);
      }
      if (after != null) {
        where.push("end_ms > ?");
        params.push(Date.parse(after));
      }
      if (before != null) {
        where.push("start_ms < ?");
        params.push(Date.parse(before));
      }
      const rows = db.prepare(`SELECT id FROM calendar_events WHERE ${where.join(" AND ")} ORDER BY start_ms`).all(...params);
      const ids = rows.map((r) => r.id);
      return { ids, total: ids.length };
    },

    updateEvent(accountId, id, fields = {}) {
      return transaction(() => {
        const r = selEvent.get(id, accountId);
        if (!r) return false;
        const e = JSON.parse(r.json);
        patchEvent(e, fields);
        const { startMs, endMs } = eventRange(e);
        upEvent.run(e.uid ?? e.id, startMs, endMs, JSON.stringify(e), id, accountId);
        bump(accountId, "CalendarEvent", id, "updated");
        return true;
      });
    },

    destroyEvent(accountId, id) {
      return transaction(() => {
        const info = delEvent.run(id, accountId);
        if (!info.changes) return false;
        bump(accountId, "CalendarEvent", id, "destroyed");
        return true;
      });
    },

    createEmail(accountId, email) {
      return transaction(() => {
        requireAccount(accountId);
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
          preview:
            email.preview ??
            (textBody ? textBody.slice(0, 256) : htmlBody ? htmlBody.replace(/<[^>]+>/g, " ").trim().slice(0, 256) : ""),
          textBody,
          htmlBody,
          messageId: email.messageId ?? null,
          inReplyTo: email.inReplyTo ?? null,
          references: email.references ?? [],
          receivedAt: email.receivedAt ?? 0,
          sentAt: email.sentAt ?? email.receivedAt ?? 0,
          size: email.size ?? (textBody ? Buffer.byteLength(textBody) : 0),
          hasAttachment: !!email.hasAttachment || (email.attachments?.length ?? 0) > 0,
          attachments: (email.attachments ?? []).map(attachmentMeta),
          blobId: email.blobId ?? null,
          returnPath: email.returnPath ?? null,
          authentication: email.authentication ?? null,
          authenticationResults: email.authenticationResults ?? [],
        };
        ins.email.run(id, accountId, JSON.stringify(rec));
        reThread(accountId);
        bump(accountId, "Email", id, "created");
        return getEmail(accountId, id);
      });
    },

    getEmails(accountId, ids) {
      return ids.map((id) => getEmail(accountId, id)).filter(Boolean);
    },

    queryEmailIds(accountId, q) {
      return queryEmails(loadEmails(accountId), q);
    },

    setEmailKeywords(accountId, id, keywords) {
      return transaction(() => {
        const e = getEmail(accountId, id);
        if (!e) return false;
        e.keywords = [...keywords];
        upEmail.run(JSON.stringify(e), id, accountId);
        bump(accountId, "Email", id, "updated");
        return true;
      });
    },

    setEmailMailboxes(accountId, id, mailboxIds) {
      return transaction(() => {
        const e = getEmail(accountId, id);
        if (!e) return false;
        e.mailboxIds = [...mailboxIds];
        upEmail.run(JSON.stringify(e), id, accountId);
        bump(accountId, "Email", id, "updated");
        return true;
      });
    },

    updateEmailContent(accountId, id, fields) {
      return transaction(() => {
        const e = getEmail(accountId, id);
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
          e.preview = e.textBody ? e.textBody.slice(0, 256) : e.htmlBody ? e.htmlBody.replace(/<[^>]+>/g, " ").trim().slice(0, 256) : "";
          e.size = e.textBody ? Buffer.byteLength(e.textBody) : e.size;
        }
        upEmail.run(JSON.stringify(e), id, accountId);
        reThread(accountId);
        bump(accountId, "Email", id, "updated");
        return true;
      });
    },

    destroyEmail(accountId, id) {
      return transaction(() => {
        const info = delEmail.run(id, accountId);
        if (!info.changes) return false;
        bump(accountId, "Email", id, "destroyed");
        return true;
      });
    },

    // Blobs (attachments). See store/blobs.mjs for the lifetime rules.
    putBlob(accountId, { bytes, type, now = Date.now() }) {
      return transaction(() => {
        requireAccount(accountId);
        const data = Buffer.from(bytes);
        const blob = { blobId: newBlobId(), type: cleanMediaType(type), size: data.length };
        insBlob.run(accountId, blob.blobId, blob.type, blob.size, data, now);
        return blob;
      });
    },

    getBlob(accountId, blobId) {
      const r = selBlob.get(accountId, String(blobId));
      return r ? { bytes: Buffer.from(r.data), type: r.type, size: r.size } : null;
    },

    // Remove blobs no email refers to that were stored before `before` (epoch ms).
    sweepBlobs(before) {
      return transaction(() => {
        let removed = 0;
        const owners = db.prepare("SELECT DISTINCT account_id FROM blobs WHERE created_at < ?").all(before);
        for (const { account_id: accountId } of owners) {
          const used = referencedBlobIds(loadEmails(accountId));
          for (const { id } of db.prepare("SELECT id FROM blobs WHERE account_id=? AND created_at < ?").all(accountId, before)) {
            if (!used.has(id)) removed += delBlob.run(accountId, id).changes;
          }
        }
        return removed;
      });
    },

    listIdentities(accountId) {
      return db.prepare("SELECT data FROM identities WHERE account_id=?").all(accountId).map((r) => JSON.parse(r.data));
    },

    addIdentity(accountId, { email, name = null, replyTo = null, bcc = null, textSignature = "", htmlSignature = "" }) {
      return transaction(() => {
        requireAccount(accountId);
        const idn = { id: nextId("id-"), accountId, email, name, replyTo, bcc, textSignature, htmlSignature, mayDelete: true };
        ins.identity.run(idn.id, accountId, JSON.stringify(idn));
        bump(accountId, "Identity", idn.id, "created");
        return { ...idn };
      });
    },

    getIdentity(accountId, id) {
      const r = db.prepare("SELECT data FROM identities WHERE id=? AND account_id=?").get(id, accountId);
      return r ? JSON.parse(r.data) : null;
    },

    // Patch mutable Identity fields (RFC 8621 §6), parity with memoryStore.
    // Only the provided keys are touched; the immutable id/email/mayDelete are
    // never mutated here. Returns true when the identity exists (was updated).
    updateIdentity(accountId, id, fields) {
      return transaction(() => {
        const idn = this.getIdentity(accountId, id);
        if (!idn) return false;
        const MUTABLE = ["name", "replyTo", "bcc", "textSignature", "htmlSignature"];
        for (const k of MUTABLE) {
          if (fields[k] !== undefined) idn[k] = fields[k];
        }
        db.prepare("UPDATE identities SET data=? WHERE id=? AND account_id=?").run(JSON.stringify(idn), id, accountId);
        bump(accountId, "Identity", id, "updated");
        return true;
      });
    },

    createSubmission(accountId, submission) {
      return transaction(() => {
        requireAccount(accountId);
        const id = submission.id ?? nextId("sub-");
        const rec = { ...submission, id };
        ins.submission.run(id, accountId, JSON.stringify(rec));
        bump(accountId, "EmailSubmission", id, "created");
        return { ...rec };
      });
    },

    getSubmissions(accountId, ids) {
      const all = db.prepare("SELECT id,data FROM submissions WHERE account_id=?").all(accountId);
      const parsed = all.map((r) => ({ id: r.id, rec: JSON.parse(r.data) }));
      const pick = ids == null ? parsed : parsed.filter((p) => ids.includes(p.id));
      return pick.map((p) => p.rec);
    },

    // ── Sieve scripts (ManageSieve storage; delivery applies the active one) ──

    putSieveScript(accountId, name, content) {
      requireAccount(accountId);
      db.prepare(
        "INSERT INTO sieve_scripts(account_id,name,content,active) VALUES(?,?,?,0) ON CONFLICT(account_id,name) DO UPDATE SET content=excluded.content",
      ).run(accountId, name, content);
    },

    setActiveSieveScript(accountId, name) {
      return transaction(() => {
        requireAccount(accountId);
        if (name == null || name === "") {
          db.prepare("UPDATE sieve_scripts SET active=0 WHERE account_id=?").run(accountId);
          return true;
        }
        const exists = db.prepare("SELECT 1 AS x FROM sieve_scripts WHERE account_id=? AND name=?").get(accountId, name);
        if (!exists) return false;
        db.prepare("UPDATE sieve_scripts SET active=0 WHERE account_id=?").run(accountId);
        db.prepare("UPDATE sieve_scripts SET active=1 WHERE account_id=? AND name=?").run(accountId, name);
        return true;
      });
    },

    listSieveScripts(accountId) {
      return db
        .prepare("SELECT name, active FROM sieve_scripts WHERE account_id=? ORDER BY name ASC")
        .all(accountId)
        .map((r) => ({ name: r.name, active: !!r.active }));
    },

    getSieveScript(accountId, name) {
      const r = db.prepare("SELECT content FROM sieve_scripts WHERE account_id=? AND name=?").get(accountId, name);
      return r ? r.content : null;
    },

    // Delivery path calls this defensively — never throws for unknown accounts.
    getActiveSieveScript(accountId) {
      const r = db.prepare("SELECT content FROM sieve_scripts WHERE account_id=? AND active=1").get(accountId);
      return r ? r.content : null;
    },

    setForwarding(accountId, { address, keepCopy = true, verified = false }) {
      transaction(() => {
        requireAccount(accountId);
        db.prepare(
          "INSERT INTO forwarding(account_id,address,keep_copy,verified,updated_at) VALUES(?,?,?,?,?) " +
          "ON CONFLICT(account_id) DO UPDATE SET address=excluded.address, keep_copy=excluded.keep_copy, verified=excluded.verified, updated_at=excluded.updated_at",
        ).run(accountId, String(address).trim(), keepCopy ? 1 : 0, verified ? 1 : 0, Date.now());
        bump(accountId, "Forwarding", "fwd", "updated");
      });
    },

    getForwarding(accountId) {
      requireAccount(accountId);
      const r = db.prepare("SELECT address, keep_copy, verified FROM forwarding WHERE account_id=?").get(accountId);
      return r ? { address: r.address, keepCopy: r.keep_copy === 1, verified: r.verified === 1 } : null;
    },

    clearForwarding(accountId) {
      transaction(() => {
        requireAccount(accountId);
        db.prepare("DELETE FROM forwarding WHERE account_id=?").run(accountId);
        bump(accountId, "Forwarding", "fwd", "updated");
      });
    },

    addAppPassword(accountId, { label, hash }) {
      return transaction(() => {
        requireAccount(accountId);
        const id = nextId("app-");
        const createdAt = Date.now();
        db.prepare("INSERT INTO app_passwords(account_id,id,label,hash,created_at,last_used_at) VALUES(?,?,?,?,?,NULL)")
          .run(accountId, id, label, hash, createdAt);
        return { id, label, hash, createdAt, lastUsedAt: null };
      });
    },

    listAppPasswords(accountId) {
      requireAccount(accountId);
      return db.prepare("SELECT id, label, hash, created_at, last_used_at FROM app_passwords WHERE account_id=? ORDER BY created_at ASC, rowid ASC")
        .all(accountId).map((r) => ({ id: r.id, label: r.label, hash: r.hash, createdAt: r.created_at, lastUsedAt: r.last_used_at ?? null }));
    },

    deleteAppPassword(accountId, id) {
      return transaction(() => {
        requireAccount(accountId);
        return !!db.prepare("DELETE FROM app_passwords WHERE account_id=? AND id=?").run(accountId, id).changes;
      });
    },

    touchAppPassword(accountId, id, ms) {
      return transaction(() => {
        requireAccount(accountId);
        db.prepare("UPDATE app_passwords SET last_used_at=? WHERE account_id=? AND id=?").run(ms, accountId, id);
      });
    },

    // Out-of-office (JMAP VacationResponse, RFC 8621 §8). A new response clears the
    // record of who was already answered, so everyone hears the new message once.
    getVacationResponse(accountId) {
      requireAccount(accountId);
      const r = db.prepare("SELECT data FROM vacation WHERE account_id=?").get(accountId);
      return { ...VACATION_DEFAULT, ...(r ? JSON.parse(r.data) : {}) };
    },

    setVacationResponse(accountId, vacation) {
      transaction(() => {
        requireAccount(accountId);
        db.prepare(
          "INSERT INTO vacation(account_id,data,updated_at) VALUES(?,?,?) " +
          "ON CONFLICT(account_id) DO UPDATE SET data=excluded.data, updated_at=excluded.updated_at",
        ).run(accountId, JSON.stringify(pickVacation(vacation)), Date.now());
        db.prepare("DELETE FROM vacation_replies WHERE account_id=?").run(accountId);
        bump(accountId, "VacationResponse", "singleton", "updated");
      });
    },

    vacationRepliedAt(accountId, address) {
      const r = db.prepare("SELECT replied_at FROM vacation_replies WHERE account_id=? AND address=?")
        .get(accountId, String(address).toLowerCase());
      return r ? r.replied_at : undefined;
    },

    recordVacationReply(accountId, address, ts) {
      db.prepare(
        "INSERT INTO vacation_replies(account_id,address,replied_at) VALUES(?,?,?) " +
        "ON CONFLICT(account_id,address) DO UPDATE SET replied_at=excluded.replied_at",
      ).run(accountId, String(address).toLowerCase(), ts);
    },

    stateOf(accountId, type) {
      const r = db.prepare("SELECT version FROM versions WHERE account_id=? AND type=?").get(accountId, type);
      return encodeState(r?.version ?? 0);
    },

    changesSince(accountId, type, sinceState, maxChanges) {
      const cur = db.prepare("SELECT version FROM versions WHERE account_id=? AND type=?").get(accountId, type)?.version ?? 0;
      const since = decodeState(sinceState);
      if (since === null || since > cur) return null;
      const rows = db
        .prepare("SELECT object_id AS objectId, change, version FROM change_log WHERE account_id=? AND type=? AND version>? ORDER BY version ASC")
        .all(accountId, type, since);
      return computeChanges(rows, cur, maxChanges);
    },

    close() {
      db.close();
    },
  };
}
