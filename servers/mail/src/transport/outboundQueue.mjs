// Durable outbound mail queue with retry and bounce handling.

import { isPermanentFailure, nextRetryAt } from "./retrySchedule.mjs";
import { buildBounce } from "./dsn.mjs";

export function createMemoryQueueStorage() {
  const rows = new Map();
  let nextId = 1;

  return {
    insert(row) {
      const id = String(nextId++);
      rows.set(id, { ...row, rcptTo: [...row.rcptTo] });
      return id;
    },
    due(nowMs, limit) {
      return [...rows.entries()]
        .filter(([, row]) => row.nextAt <= nowMs)
        .sort(([, left], [, right]) => left.nextAt - right.nextAt)
        .slice(0, limit)
        .map(([id, row]) => ({ id, ...row, rcptTo: [...row.rcptTo] }));
    },
    update(id, patch) {
      const row = rows.get(id);
      if (!row) return;
      rows.set(id, { ...row, ...patch, rcptTo: patch.rcptTo ? [...patch.rcptTo] : [...row.rcptTo] });
    },
    remove(id) {
      rows.delete(id);
    },
    count() {
      return rows.size;
    },
  };
}

function errorText(value) {
  if (value instanceof Error && value.message) return value.message;
  if (value && typeof value === "object" && "message" in value) return String(value.message);
  return String(value ?? "temporary delivery failure");
}

function boundedError(value) {
  return errorText(value).slice(0, 500);
}

export function createOutboundQueue({ storage, transport, now = Date.now, postmaster, deliverLocal = null, logger = console }) {
  let timer = null;
  let running = false;

  function enqueue({ mailFrom, rcptTo, raw, messageId }) {
    if (!Array.isArray(rcptTo) || rcptTo.length === 0) throw new TypeError("rcptTo must not be empty");
    if (typeof raw !== "string") throw new TypeError("raw must be a string");
    const queuedAt = now();
    return storage.insert({ mailFrom, rcptTo: [...rcptTo], raw, messageId, firstQueuedAt: queuedAt, attempts: 0, nextAt: queuedAt, lastError: null });
  }

  async function bounce(row, reason, nowMs) {
    if (row.mailFrom === null || row.mailFrom === undefined || row.mailFrom === "") return;
    if (row.mailFrom === "<>") return;
    const bounceRaw = buildBounce({
      from: postmaster,
      to: row.mailFrom,
      originalMessageId: row.messageId,
      failedRecipients: row.rcptTo,
      reason,
      date: new Date(nowMs).toUTCString(),
    });
    if (typeof deliverLocal === "function") {
      try {
        await deliverLocal({ to: row.mailFrom, raw: bounceRaw });
      } catch (error) {
        logger.warn(error);
      }
    }
  }

  async function runDue(limit = 50) {
    const result = { sent: 0, retried: 0, bounced: 0 };
    const rows = storage.due(now(), limit);
    for (const row of rows) {
      let response;
      let failure;
      try {
        response = await transport.send({ mailFrom: row.mailFrom, rcptTo: row.rcptTo, raw: row.raw });
      } catch (error) {
        failure = error;
      }

      if (!failure && Number.isInteger(response?.code) && response.code >= 200 && response.code < 300) {
        storage.remove(row.id);
        result.sent += 1;
        continue;
      }

      const reason = failure ? boundedError(failure) : boundedError(response?.text ?? response?.code ?? "temporary delivery failure");
      const code = failure ? failure.smtpCode : response?.code;
      if (isPermanentFailure(code)) {
        await bounce(row, reason, now());
        storage.remove(row.id);
        result.bounced += 1;
        continue;
      }

      const nowMs = now();
      const nextAt = nextRetryAt(row.firstQueuedAt, row.attempts, nowMs);
      if (nextAt === null) {
        await bounce(row, reason, nowMs);
        storage.remove(row.id);
        result.bounced += 1;
        continue;
      }

      storage.update(row.id, {
        attempts: row.attempts + 1,
        nextAt,
        lastError: reason,
      });
      result.retried += 1;
    }
    return result;
  }

  return {
    enqueue,
    asTransport() {
      return {
        kind: "queue",
        async send({ mailFrom, rcptTo, raw, messageId }) {
          const recipients = rcptTo.map((recipient) => typeof recipient === "string" ? recipient : recipient.email);
          // One row per recipient domain, so each row can be delivered (and retried) on its own.
          const byDomain = new Map();
          for (const recipient of recipients) {
            const domain = String(recipient).split("@").pop().toLowerCase();
            if (!byDomain.has(domain)) byDomain.set(domain, []);
            byDomain.get(domain).push(recipient);
          }
          const ids = [...byDomain.values()].map((group) => enqueue({ mailFrom, rcptTo: group, raw, messageId }));
          return { code: 250, text: `queued as ${ids.join(",")}` };
        },
      };
    },
    runDue,
    start(intervalMs = 30000) {
      if (timer) return;
      timer = setInterval(async () => {
        if (running) return;
        running = true;
        try {
          await runDue();
        } catch (error) {
          logger.warn(error);
        } finally {
          running = false;
        }
      }, intervalMs);
      timer.unref();
    },
    stop() {
      if (timer) clearInterval(timer);
      timer = null;
    },
    size() {
      return storage.count();
    },
  };
}
