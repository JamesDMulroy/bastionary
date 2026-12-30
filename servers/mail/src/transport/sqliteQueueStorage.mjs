// Durable storage for the outbound queue, kept in SQLite so queued mail
// survives a restart. Same interface as createMemoryQueueStorage().

import { DatabaseSync } from "node:sqlite";

const QUEUE_SCHEMA = `
CREATE TABLE IF NOT EXISTS outbound_queue (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  mail_from TEXT,
  rcpt_to TEXT NOT NULL,
  raw TEXT NOT NULL,
  message_id TEXT,
  first_queued_at INTEGER NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0,
  next_at INTEGER NOT NULL,
  last_error TEXT
);
CREATE INDEX IF NOT EXISTS outbound_queue_next_at ON outbound_queue (next_at);
`;

function toRow(r) {
  return {
    id: String(r.id),
    mailFrom: r.mail_from,
    rcptTo: JSON.parse(r.rcpt_to),
    raw: r.raw,
    messageId: r.message_id,
    firstQueuedAt: Number(r.first_queued_at),
    attempts: Number(r.attempts),
    nextAt: Number(r.next_at),
    lastError: r.last_error,
  };
}

export function createSqliteQueueStorage(pathOrDb = ":memory:") {
  const db = typeof pathOrDb === "string" ? new DatabaseSync(pathOrDb) : pathOrDb;
  db.exec(QUEUE_SCHEMA);
  const insertStmt = db.prepare(
    "INSERT INTO outbound_queue (mail_from, rcpt_to, raw, message_id, first_queued_at, attempts, next_at, last_error) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
  );
  const dueStmt = db.prepare("SELECT * FROM outbound_queue WHERE next_at <= ? ORDER BY next_at, id LIMIT ?");
  const updateStmt = db.prepare("UPDATE outbound_queue SET attempts = ?, next_at = ?, last_error = ? WHERE id = ?");
  const getStmt = db.prepare("SELECT * FROM outbound_queue WHERE id = ?");
  const removeStmt = db.prepare("DELETE FROM outbound_queue WHERE id = ?");
  const countStmt = db.prepare("SELECT COUNT(*) AS n FROM outbound_queue");

  return {
    insert(row) {
      const info = insertStmt.run(
        row.mailFrom ?? null,
        JSON.stringify(row.rcptTo),
        row.raw,
        row.messageId ?? null,
        row.firstQueuedAt,
        row.attempts ?? 0,
        row.nextAt,
        row.lastError ?? null,
      );
      return String(info.lastInsertRowid);
    },
    due(nowMs, limit) {
      return dueStmt.all(nowMs, limit).map(toRow);
    },
    update(id, patch) {
      const current = getStmt.get(Number(id));
      if (!current) return;
      const row = { ...toRow(current), ...patch };
      updateStmt.run(row.attempts, row.nextAt, row.lastError ?? null, Number(id));
    },
    remove(id) {
      removeStmt.run(Number(id));
    },
    count() {
      return Number(countStmt.get().n);
    },
  };
}
