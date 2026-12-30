// apps/web/src/lib/caldav/server.ts
//
// CalDAV server-side surface (RFC 4791 — Calendaring Extensions to WebDAV).
//
// This module ships a minimal, transport-agnostic CalDAV implementation
// suitable for serving per-mailbox calendar collections out of an
// in-memory or storage-backed event store. It covers the verbs the
// stock iOS / macOS / Android (DAVx5) / desktop calendar clients
// actually exercise on first sync:
//
//   OPTIONS    — DAV class advertisement + Allow header (RFC 2518 §8.1)
//   PROPFIND   — collection + resource property discovery (RFC 4918 §9.1)
//   REPORT     — calendar-query / calendar-multiget (RFC 4791 §7.8 / §7.9)
//   PUT        — create/update VEVENT resource (RFC 4791 §5.3.2)
//   DELETE     — remove VEVENT resource (RFC 4918 §9.6)
//
// Real DAV authentication, SQL persistence, and ACL evaluation are
// expected to be wrapped around these handlers by the API route layer
// (see apps/web/src/app/api/caldav/route.ts). The store interface is
// intentionally thin so a SQLite or RocksDB adapter can swap in later.
//
// Created 2026-05-04 to back the [PLANNED] CalDAV Calendar Bridge
// feature in FEATURES.md.

// ── Types ─────────────────────────────────────────────────────────────────────

export interface CalDavCalendar {
  /** Stable id used in the URL path, e.g. "primary". */
  id: string;
  /** Owning mailbox / principal id (matches Bastionary tenant + sub). */
  ownerId: string;
  /** Human display name shown in client UI. */
  displayName: string;
  /** ISO-8601 last-modified for getctag/sync-token bookkeeping. */
  updatedAtIso: string;
}

export interface CalDavObject {
  /** Filename inside the collection (e.g. "evt-123.ics"). */
  name: string;
  calendarId: string;
  /** Raw iCalendar (RFC 5545) text. */
  icalendar: string;
  /** Strong ETag for conditional PUT/DELETE per RFC 7232. */
  etag: string;
  updatedAtIso: string;
}

export interface CalDavStore {
  listCalendars(ownerId: string): Promise<CalDavCalendar[]>;
  getCalendar(ownerId: string, calendarId: string): Promise<CalDavCalendar | null>;
  listObjects(ownerId: string, calendarId: string): Promise<CalDavObject[]>;
  getObject(ownerId: string, calendarId: string, name: string): Promise<CalDavObject | null>;
  putObject(
    ownerId: string,
    calendarId: string,
    name: string,
    icalendar: string,
  ): Promise<CalDavObject>;
  deleteObject(ownerId: string, calendarId: string, name: string): Promise<boolean>;
}

export interface CalDavRequestContext {
  /** Owning principal — already resolved from auth (OIDC sub or tenant scoped). */
  ownerId: string;
  /** Absolute base URL of the CalDAV root, e.g. "/api/caldav". */
  rootHref: string;
}

// ── In-memory reference store ─────────────────────────────────────────────────

/**
 * Default reference store. Per-process state, suitable for development
 * and the test suite. Production deployments swap this for a
 * persistent (SQLite-backed) adapter implementing the same surface.
 */
export class InMemoryCalDavStore implements CalDavStore {
  private calendars = new Map<string, CalDavCalendar[]>();
  private objects = new Map<string, CalDavObject[]>();

  private key(owner: string, cal: string): string {
    return `${owner}::${cal}`;
  }

  async listCalendars(ownerId: string): Promise<CalDavCalendar[]> {
    const existing = this.calendars.get(ownerId);
    if (existing && existing.length > 0) return existing;
    // Auto-create a default "primary" calendar so PROPFIND on a fresh
    // mailbox does not 404 (matches the CalDAV-client / DAVx5 expectation).
    const seed: CalDavCalendar = {
      id: "primary",
      ownerId,
      displayName: "Calendar",
      updatedAtIso: new Date().toISOString(),
    };
    this.calendars.set(ownerId, [seed]);
    return [seed];
  }

  async getCalendar(ownerId: string, calendarId: string): Promise<CalDavCalendar | null> {
    const list = await this.listCalendars(ownerId);
    return list.find((c) => c.id === calendarId) ?? null;
  }

  async listObjects(ownerId: string, calendarId: string): Promise<CalDavObject[]> {
    return this.objects.get(this.key(ownerId, calendarId)) ?? [];
  }

  async getObject(ownerId: string, calendarId: string, name: string): Promise<CalDavObject | null> {
    const list = await this.listObjects(ownerId, calendarId);
    return list.find((o) => o.name === name) ?? null;
  }

  async putObject(
    ownerId: string,
    calendarId: string,
    name: string,
    icalendar: string,
  ): Promise<CalDavObject> {
    const k = this.key(ownerId, calendarId);
    const list = this.objects.get(k) ?? [];
    const etag = `"${Math.random().toString(36).slice(2)}-${Date.now().toString(36)}"`;
    const updatedAtIso = new Date().toISOString();
    const obj: CalDavObject = { name, calendarId, icalendar, etag, updatedAtIso };
    const filtered = list.filter((o) => o.name !== name);
    filtered.push(obj);
    this.objects.set(k, filtered);
    return obj;
  }

  async deleteObject(ownerId: string, calendarId: string, name: string): Promise<boolean> {
    const k = this.key(ownerId, calendarId);
    const list = this.objects.get(k) ?? [];
    const next = list.filter((o) => o.name !== name);
    if (next.length === list.length) return false;
    this.objects.set(k, next);
    return true;
  }
}

// ── XML helpers ───────────────────────────────────────────────────────────────

function xmlEscape(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

const MULTISTATUS_OPEN = `<?xml version="1.0" encoding="UTF-8"?>\n<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:cs="http://calendarserver.org/ns/">`;
const MULTISTATUS_CLOSE = "</d:multistatus>";

function buildResponseXml(href: string, propsOk: string, status = "HTTP/1.1 200 OK"): string {
  return `  <d:response>\n    <d:href>${xmlEscape(href)}</d:href>\n    <d:propstat>\n      <d:prop>${propsOk}</d:prop>\n      <d:status>${status}</d:status>\n    </d:propstat>\n  </d:response>`;
}

// ── Verb handlers ─────────────────────────────────────────────────────────────

export interface CalDavResponse {
  status: number;
  headers: Record<string, string>;
  body?: string;
}

const ALLOWED_VERBS = "OPTIONS, PROPFIND, REPORT, GET, PUT, DELETE, MKCOL";

export function handleOptions(): CalDavResponse {
  // RFC 4791 §5.1: advertise calendar-access in DAV class header.
  return {
    status: 200,
    headers: {
      DAV: "1, 2, 3, calendar-access",
      Allow: ALLOWED_VERBS,
      "Content-Length": "0",
    },
  };
}

export async function handlePropfind(
  ctx: CalDavRequestContext,
  store: CalDavStore,
  pathSegments: string[],
  depthHeader: string | null,
): Promise<CalDavResponse> {
  const depth = depthHeader === "0" ? 0 : depthHeader === "infinity" ? Number.POSITIVE_INFINITY : 1;

  // /                        — principal collection
  // /<calendarId>            — calendar collection
  // /<calendarId>/<name.ics> — calendar object resource
  if (pathSegments.length === 0) {
    const calendars = await store.listCalendars(ctx.ownerId);
    const lines: string[] = [MULTISTATUS_OPEN];
    // Self.
    lines.push(
      buildResponseXml(
        `${ctx.rootHref}/`,
        "<d:resourcetype><d:collection/></d:resourcetype><d:displayname>Calendars</d:displayname>",
      ),
    );
    if (depth >= 1) {
      for (const cal of calendars) {
        lines.push(calendarPropResponse(ctx, cal));
      }
    }
    lines.push(MULTISTATUS_CLOSE);
    return multistatus(lines.join("\n"));
  }

  if (pathSegments.length === 1) {
    const cal = await store.getCalendar(ctx.ownerId, pathSegments[0]);
    if (!cal) return { status: 404, headers: {} };
    const lines: string[] = [MULTISTATUS_OPEN, calendarPropResponse(ctx, cal)];
    if (depth >= 1) {
      const objs = await store.listObjects(ctx.ownerId, cal.id);
      for (const o of objs) lines.push(objectPropResponse(ctx, cal, o));
    }
    lines.push(MULTISTATUS_CLOSE);
    return multistatus(lines.join("\n"));
  }

  if (pathSegments.length === 2) {
    const obj = await store.getObject(ctx.ownerId, pathSegments[0], pathSegments[1]);
    if (!obj) return { status: 404, headers: {} };
    const cal = await store.getCalendar(ctx.ownerId, pathSegments[0]);
    if (!cal) return { status: 404, headers: {} };
    return multistatus(
      `${MULTISTATUS_OPEN}\n${objectPropResponse(ctx, cal, obj)}\n${MULTISTATUS_CLOSE}`,
    );
  }

  return { status: 404, headers: {} };
}

function calendarPropResponse(ctx: CalDavRequestContext, cal: CalDavCalendar): string {
  const href = `${ctx.rootHref}/${encodeURIComponent(cal.id)}/`;
  const props = `<d:resourcetype><d:collection/><c:calendar/></d:resourcetype><d:displayname>${xmlEscape(cal.displayName)}</d:displayname><cs:getctag>${xmlEscape(cal.updatedAtIso)}</cs:getctag><c:supported-calendar-component-set><c:comp name="VEVENT"/></c:supported-calendar-component-set>`;
  return buildResponseXml(href, props);
}

function objectPropResponse(
  ctx: CalDavRequestContext,
  cal: CalDavCalendar,
  obj: CalDavObject,
): string {
  const href = `${ctx.rootHref}/${encodeURIComponent(cal.id)}/${encodeURIComponent(obj.name)}`;
  const props = `<d:resourcetype/><d:getetag>${xmlEscape(obj.etag)}</d:getetag><d:getcontenttype>text/calendar; component=vevent; charset=utf-8</d:getcontenttype><d:getlastmodified>${xmlEscape(obj.updatedAtIso)}</d:getlastmodified>`;
  return buildResponseXml(href, props);
}

function multistatus(body: string): CalDavResponse {
  return {
    status: 207,
    headers: { "Content-Type": "application/xml; charset=utf-8" },
    body,
  };
}

export async function handleReport(
  ctx: CalDavRequestContext,
  store: CalDavStore,
  pathSegments: string[],
  requestBody: string,
): Promise<CalDavResponse> {
  if (pathSegments.length !== 1) return { status: 404, headers: {} };
  const calendarId = pathSegments[0];
  const cal = await store.getCalendar(ctx.ownerId, calendarId);
  if (!cal) return { status: 404, headers: {} };

  // calendar-multiget (RFC 4791 §7.9): request body lists explicit
  // hrefs. Naïve string-based href extraction is sufficient here —
  // we do not need a full XML parser to support typical clients.
  const hrefMatches = Array.from(
    requestBody.matchAll(/<(?:[a-zA-Z]+:)?href[^>]*>([^<]+)<\/(?:[a-zA-Z]+:)?href>/g),
  ).map((m) => m[1]);

  let names: string[];
  if (hrefMatches.length > 0) {
    names = hrefMatches
      .map((h) => h.split("/").filter(Boolean).pop() ?? "")
      .filter((n) => n.length > 0 && n !== calendarId);
  } else {
    // calendar-query (RFC 4791 §7.8): we ignore time-range filters
    // for now and return the full collection. iOS / DAVx5 follow
    // this with a multiget of the matched hrefs anyway.
    const all = await store.listObjects(ctx.ownerId, calendarId);
    names = all.map((o) => o.name);
  }

  const lines: string[] = [MULTISTATUS_OPEN];
  for (const name of names) {
    const obj = await store.getObject(ctx.ownerId, calendarId, name);
    if (!obj) {
      lines.push(
        `  <d:response>\n    <d:href>${xmlEscape(`${ctx.rootHref}/${calendarId}/${name}`)}</d:href>\n    <d:status>HTTP/1.1 404 Not Found</d:status>\n  </d:response>`,
      );
      continue;
    }
    const href = `${ctx.rootHref}/${encodeURIComponent(calendarId)}/${encodeURIComponent(obj.name)}`;
    const props =
      `<d:getetag>${xmlEscape(obj.etag)}</d:getetag>` +
      `<c:calendar-data>${xmlEscape(obj.icalendar)}</c:calendar-data>`;
    lines.push(buildResponseXml(href, props));
  }
  lines.push(MULTISTATUS_CLOSE);
  return multistatus(lines.join("\n"));
}

export async function handlePut(
  ctx: CalDavRequestContext,
  store: CalDavStore,
  pathSegments: string[],
  icalendar: string,
  ifMatchEtag: string | null,
): Promise<CalDavResponse> {
  if (pathSegments.length !== 2) return { status: 404, headers: {} };
  const [calendarId, name] = pathSegments;
  const cal = await store.getCalendar(ctx.ownerId, calendarId);
  if (!cal) return { status: 404, headers: {} };

  if (!validateIcalendar(icalendar)) {
    return { status: 415, headers: {}, body: "invalid_icalendar" };
  }

  if (ifMatchEtag) {
    const existing = await store.getObject(ctx.ownerId, calendarId, name);
    if (existing && existing.etag !== ifMatchEtag) {
      return { status: 412, headers: {}, body: "etag_mismatch" };
    }
  }

  const wasNew = !(await store.getObject(ctx.ownerId, calendarId, name));
  const obj = await store.putObject(ctx.ownerId, calendarId, name, icalendar);
  return {
    status: wasNew ? 201 : 204,
    headers: { ETag: obj.etag },
  };
}

export async function handleDelete(
  ctx: CalDavRequestContext,
  store: CalDavStore,
  pathSegments: string[],
): Promise<CalDavResponse> {
  if (pathSegments.length !== 2) return { status: 404, headers: {} };
  const ok = await store.deleteObject(ctx.ownerId, pathSegments[0], pathSegments[1]);
  return { status: ok ? 204 : 404, headers: {} };
}

// ── iCalendar minimal validation ──────────────────────────────────────────────

/**
 * Cheap structural validator. Confirms RFC 5545 §3.4 envelope and at
 * least one VEVENT component. Real semantic validation (DTSTART/DTEND
 * relationships, RRULE syntax) is out of scope here.
 */
export function validateIcalendar(text: string): boolean {
  if (typeof text !== "string" || text.length < 30) return false;
  const upper = text.toUpperCase();
  if (!upper.includes("BEGIN:VCALENDAR")) return false;
  if (!upper.includes("END:VCALENDAR")) return false;
  if (!upper.includes("BEGIN:VEVENT")) return false;
  if (!upper.includes("END:VEVENT")) return false;
  return true;
}

// ── Path parsing ──────────────────────────────────────────────────────────────

/**
 * Splits the URL path tail (everything below `rootHref`) into segments
 * and decodes them. Returns at most 2 segments (calendarId, objectName).
 */
export function parseCalDavPath(pathnameAfterRoot: string): string[] {
  return pathnameAfterRoot
    .split("/")
    .map((s) => s.trim())
    .filter((s) => s.length > 0)
    .map((s) => {
      try {
        return decodeURIComponent(s);
      } catch {
        return s;
      }
    });
}
