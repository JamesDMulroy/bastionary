// CalDAV (RFC 4791 over WebDAV, RFC 4918): calendar sync for phones and desktop
// apps (Apple Calendar, Thunderbird, DAVx5 on Android, Outlook CalDAV add-ins).
//
//   /.well-known/caldav                      -> 301 /dav/  (RFC 6764 discovery)
//   /dav/                                    root: current-user-principal
//   /dav/principals/{account}/               principal: calendar-home-set
//   /dav/calendars/{account}/                calendar home: lists calendars
//   /dav/calendars/{account}/{calendar}/     a calendar collection
//   /dav/calendars/{account}/{calendar}/{name}.ics   one event
//
// Methods: OPTIONS, PROPFIND (Depth 0/1), PROPPATCH (name, colour), REPORT
// (calendar-query, calendar-multiget), GET/HEAD, PUT, DELETE. Change detection
// is by getctag + getetag, which every client listed supports.
//
// Auth: HTTP Basic with the account email and an app password (auth/appPassword.mjs),
// or the webmail's Bearer token. A path naming another account answers 404.
// Failed Basic sign-ins are limited per client address.

import { createHash } from "node:crypto";
import { parseIcs } from "../calendar/ics.mjs";
import { eventFieldsFromParsed, groupByUid } from "../calendar/eventFields.mjs";
import { eventToIcs } from "../calendar/eventIcs.mjs";
import { eventRange } from "../store/events.mjs";
import { parseBasicAuth, verifyAppPassword } from "../auth/appPassword.mjs";
import { NS, child, children, el, is, key, multistatus, parseXml, raw } from "./xml.mjs";

const MAX_ICS_BYTES = 1024 * 1024;
const MAX_XML_BYTES = 256 * 1024;
const FAIL_LIMIT = 10;
const FAIL_WINDOW_MS = 15 * 60 * 1000;
const AUTH_CACHE_MS = 5 * 60 * 1000;
const AUTH_CACHE_MAX = 2000;

const D = (n) => `{${NS.D}}${n}`;
const C = (n) => `{${NS.C}}${n}`;
const CS = (n) => `{${NS.CS}}${n}`;
const A = (n) => `{${NS.A}}${n}`;

const sha1 = (s) => createHash("sha1").update(s).digest("hex");
const sha256 = (s) => createHash("sha256").update(s).digest("hex");

class DavError extends Error {
  constructor(status, condition = null, headers = {}) {
    super(`DAV ${status}`);
    this.status = status;
    this.condition = condition; // "{ns}name" of a precondition element, if any
    this.headers = headers;
  }
}

function readLimited(req, limit) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on("data", (c) => {
      size += c.length;
      if (size > limit) {
        reject(new DavError(413));
        req.destroy();
        return;
      }
      chunks.push(c);
    });
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

async function readXml(req) {
  const text = await readLimited(req, MAX_XML_BYTES);
  if (!text.trim()) return null;
  try {
    return parseXml(text);
  } catch {
    throw new DavError(400);
  }
}

function sendText(res, status, body, headers = {}) {
  const buf = Buffer.from(body ?? "", "utf8");
  res.writeHead(status, { "Content-Length": buf.length, ...headers });
  res.end(res.req?.method === "HEAD" ? undefined : buf);
}

function sendMultistatus(res, responses) {
  sendText(res, 207, multistatus(responses), { "Content-Type": "application/xml; charset=utf-8" });
}

function sendError(res, err) {
  const headers = { ...err.headers };
  if (!err.condition) return sendText(res, err.status, "", headers);
  const body = '<?xml version="1.0" encoding="utf-8"?>\n' +
    `<d:error xmlns:d="DAV:" xmlns:cal="${NS.C}">${el(err.condition)}</d:error>`;
  return sendText(res, err.status, body, { "Content-Type": "application/xml; charset=utf-8", ...headers });
}

// One <response>: found props under 200, the rest under 404.
function response(href, found, missing = []) {
  const stats = [];
  const ok = Object.entries(found).map(([k, v]) => el(k, v));
  if (ok.length) stats.push(el(D("propstat"), [el(D("prop"), ok), el(D("status"), "HTTP/1.1 200 OK")]));
  if (missing.length) {
    stats.push(el(D("propstat"), [el(D("prop"), missing.map((k) => el(k))), el(D("status"), "HTTP/1.1 404 Not Found")]));
  }
  return el(D("response"), [el(D("href"), href), ...stats]);
}

const href = (...segs) => "/dav/" + segs.map((s) => encodeURIComponent(s) + "/").join("");

export function createCalDav({ store, resolveToken = null, clientIp = (req) => req.socket?.remoteAddress ?? "", now = Date.now }) {
  const failures = new Map(); // ip -> { count, resetAt }
  const authCache = new Map(); // sha256(user \0 pass) -> { accountId, exp }

  function blocked(ip) {
    const f = failures.get(ip);
    if (!f) return 0;
    if (f.resetAt <= now()) {
      failures.delete(ip);
      return 0;
    }
    return f.count >= FAIL_LIMIT ? Math.ceil((f.resetAt - now()) / 1000) : 0;
  }

  function noteFailure(ip) {
    const f = failures.get(ip);
    if (f && f.resetAt > now()) f.count += 1;
    else failures.set(ip, { count: 1, resetAt: now() + FAIL_WINDOW_MS });
    if (failures.size > 10000) failures.delete(failures.keys().next().value);
  }

  async function authenticate(req) {
    const h = req.headers["authorization"];
    if (typeof h === "string" && h.startsWith("Bearer ") && resolveToken) {
      try {
        return (await resolveToken(h.slice(7).trim())) || null;
      } catch {
        throw new DavError(503, null, { "Retry-After": "30" });
      }
    }
    const basic = parseBasicAuth(h);
    if (!basic) return null;
    const ip = clientIp(req);
    const wait = blocked(ip);
    if (wait) throw new DavError(429, null, { "Retry-After": String(wait) });
    const ck = sha256(`${basic.user}\0${basic.pass}`);
    const hit = authCache.get(ck);
    if (hit && hit.exp > now() && store.getAccount(hit.accountId)) return hit.accountId;
    const accountId = verifyAppPassword(store, basic.user, basic.pass);
    if (!accountId) {
      authCache.delete(ck);
      noteFailure(ip);
      return null;
    }
    if (authCache.size >= AUTH_CACHE_MAX) authCache.delete(authCache.keys().next().value);
    authCache.set(ck, { accountId, exp: now() + AUTH_CACHE_MS });
    return accountId;
  }

  /** Drop cached sign-ins (call after an app password is deleted). */
  function forgetSignIns() {
    authCache.clear();
  }

  // ---- resources ----------------------------------------------------------

  const icsOf = (ev) => ev.ics ?? eventToIcs(ev);
  const etagOf = (ev) => `"${sha1(icsOf(ev))}"`;
  const nameOf = (ev) => ev.davName ?? `${ev.id}.ics`;

  function eventsIn(accountId, calendarId) {
    const { ids } = store.queryEventIds(accountId, { calendarIds: [calendarId] });
    return store.getEvents(accountId, ids);
  }

  function findByName(accountId, calendarId, name) {
    return eventsIn(accountId, calendarId).find((e) => nameOf(e) === name) ?? null;
  }

  function ctagOf(accountId, calendarId) {
    const parts = eventsIn(accountId, calendarId).map((e) => `${e.id}:${etagOf(e)}`).sort();
    return sha1(`${calendarId}\n${parts.join("\n")}`);
  }

  // Parse /dav/... into { kind, accountId?, calendarId?, name? }.
  function route(path) {
    const segs = path.slice("/dav/".length).split("/").filter((s, i, a) => s !== "" || i < a.length - 1);
    let parts;
    try {
      parts = segs.filter(Boolean).map(decodeURIComponent);
    } catch {
      throw new DavError(400);
    }
    if (parts.some((p) => /[\x00-\x1f\x7f/\\]/.test(p) || p === "." || p === "..")) throw new DavError(400);
    if (parts.length === 0) return { kind: "root" };
    if (parts[0] === "principals" && parts.length === 2) return { kind: "principal", accountId: parts[1] };
    if (parts[0] === "calendars" && parts.length === 2) return { kind: "home", accountId: parts[1] };
    if (parts[0] === "calendars" && parts.length === 3) return { kind: "calendar", accountId: parts[1], calendarId: parts[2] };
    if (parts[0] === "calendars" && parts.length === 4) {
      return { kind: "event", accountId: parts[1], calendarId: parts[2], name: parts[3] };
    }
    throw new DavError(404);
  }

  // ---- properties ---------------------------------------------------------

  function principalProps(accountId) {
    const account = store.getAccount(accountId);
    return {
      [D("current-user-principal")]: [el(D("href"), href("principals", accountId))],
      [D("principal-URL")]: [el(D("href"), href("principals", accountId))],
      [C("calendar-home-set")]: [el(D("href"), href("calendars", accountId))],
      [C("calendar-user-address-set")]: account?.email ? [el(D("href"), `mailto:${account.email}`)] : "",
      [D("displayname")]: account?.email ?? accountId,
      [D("resourcetype")]: [el(D("principal"))],
      [D("owner")]: [el(D("href"), href("principals", accountId))],
    };
  }

  const privileges = [el(D("privilege"), [el(D("all"))]), el(D("privilege"), [el(D("read"))]), el(D("privilege"), [el(D("write"))])];

  function calendarProps(accountId, cal) {
    return {
      [D("resourcetype")]: [el(D("collection")), el(C("calendar"))],
      [D("displayname")]: cal.name ?? "Calendar",
      [A("calendar-color")]: cal.color ?? "",
      [CS("getctag")]: ctagOf(accountId, cal.id),
      [C("supported-calendar-component-set")]: raw(`<cal:comp name="VEVENT"/>`),
      [D("supported-report-set")]: [
        el(D("supported-report"), [el(D("report"), [el(C("calendar-multiget"))])]),
        el(D("supported-report"), [el(D("report"), [el(C("calendar-query"))])]),
      ],
      [D("current-user-privilege-set")]: privileges,
      [D("owner")]: [el(D("href"), href("principals", accountId))],
      [D("current-user-principal")]: [el(D("href"), href("principals", accountId))],
    };
  }

  function eventProps(ev, withData) {
    const props = {
      [D("resourcetype")]: "",
      [D("getetag")]: etagOf(ev),
      [D("getcontenttype")]: "text/calendar; charset=utf-8; component=vevent",
    };
    if (withData) props[C("calendar-data")] = icsOf(ev);
    return props;
  }

  // Keep only the props asked for (null = all), naming the rest as missing.
  function pick(all, wanted) {
    if (!wanted) return { found: all, missing: [] };
    const found = {};
    const missing = [];
    for (const k of wanted) {
      if (k in all) found[k] = all[k];
      else missing.push(k);
    }
    return { found, missing };
  }

  function wantedProps(body) {
    if (!body) return null; // allprop
    const prop = child(body, NS.D, "prop");
    if (!prop) return null;
    return prop.children.map(key);
  }

  function requireCalendar(accountId, calendarId) {
    const cal = store.getCalendar(accountId, calendarId);
    if (!cal) throw new DavError(404);
    return cal;
  }

  // ---- methods ------------------------------------------------------------

  async function propfind(req, res, r, me) {
    const depth = String(req.headers["depth"] ?? "1").toLowerCase() === "0" ? 0 : 1;
    const body = await readXml(req);
    if (body && !is(body, NS.D, "propfind")) throw new DavError(400);
    const wanted = wantedProps(body);
    const out = [];
    const add = (h, all) => {
      const { found, missing } = pick(all, wanted);
      out.push(response(h, found, missing));
    };
    if (r.kind === "root") {
      add("/dav/", { [D("resourcetype")]: [el(D("collection"))], [D("current-user-principal")]: [el(D("href"), href("principals", me))] });
    } else if (r.kind === "principal") {
      add(href("principals", me), principalProps(me));
    } else if (r.kind === "home") {
      add(href("calendars", me), {
        [D("resourcetype")]: [el(D("collection"))],
        [D("displayname")]: "Calendars",
        [D("current-user-principal")]: [el(D("href"), href("principals", me))],
        [D("owner")]: [el(D("href"), href("principals", me))],
        [D("current-user-privilege-set")]: privileges,
      });
      if (depth === 1) for (const cal of store.listCalendars(me)) add(href("calendars", me, cal.id), calendarProps(me, cal));
    } else if (r.kind === "calendar") {
      const cal = requireCalendar(me, r.calendarId);
      add(href("calendars", me, cal.id), calendarProps(me, cal));
      if (depth === 1) {
        for (const ev of eventsIn(me, cal.id)) add(href("calendars", me, cal.id) + encodeURIComponent(nameOf(ev)), eventProps(ev, false));
      }
    } else {
      requireCalendar(me, r.calendarId);
      const ev = findByName(me, r.calendarId, r.name);
      if (!ev) throw new DavError(404);
      add(href("calendars", me, r.calendarId) + encodeURIComponent(r.name), eventProps(ev, false));
    }
    sendMultistatus(res, out);
  }

  async function proppatch(req, res, r, me) {
    if (r.kind !== "calendar") throw new DavError(403);
    const cal = requireCalendar(me, r.calendarId);
    const body = await readXml(req);
    if (!body || !is(body, NS.D, "propertyupdate")) throw new DavError(400);
    const changes = {};
    const ok = [];
    const refused = [];
    for (const action of body.children) {
      const remove = is(action, NS.D, "remove");
      if (!remove && !is(action, NS.D, "set")) continue;
      for (const p of child(action, NS.D, "prop")?.children ?? []) {
        if (is(p, NS.D, "displayname")) {
          changes.name = remove ? "Calendar" : p.text.trim().slice(0, 200) || "Calendar";
          ok.push(key(p));
        } else if (is(p, NS.A, "calendar-color")) {
          const color = p.text.trim();
          changes.color = remove || !/^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$/.test(color) ? null : color;
          ok.push(key(p));
        } else {
          refused.push(key(p));
        }
      }
    }
    // RFC 4918 9.2: all or nothing.
    if (refused.length) {
      const stats = [
        el(D("propstat"), [el(D("prop"), refused.map((k) => el(k))), el(D("status"), "HTTP/1.1 403 Forbidden")]),
      ];
      if (ok.length) stats.push(el(D("propstat"), [el(D("prop"), ok.map((k) => el(k))), el(D("status"), "HTTP/1.1 424 Failed Dependency")]));
      return sendMultistatus(res, [el(D("response"), [el(D("href"), href("calendars", me, cal.id)), ...stats])]);
    }
    if (Object.keys(changes).length) store.updateCalendar(me, cal.id, changes);
    const stats = ok.length ? [el(D("propstat"), [el(D("prop"), ok.map((k) => el(k))), el(D("status"), "HTTP/1.1 200 OK")])] : [];
    sendMultistatus(res, [el(D("response"), [el(D("href"), href("calendars", me, cal.id)), ...stats])]);
  }

  // A calendar-query <time-range start end> as epoch ms, or nulls.
  function timeRange(filter) {
    let found = null;
    const walk = (n) => {
      for (const c of n.children) {
        if (is(c, NS.C, "time-range")) found = c;
        else walk(c);
      }
    };
    if (filter) walk(filter);
    if (!found) return null;
    const ms = (v) => {
      const m = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z$/.exec(v ?? "");
      return m ? Date.UTC(+m[1], m[2] - 1, +m[3], +m[4], +m[5], +m[6]) : null;
    };
    return { start: ms(found.attrs.start), end: ms(found.attrs.end) };
  }

  async function report(req, res, r, me) {
    if (r.kind !== "calendar") throw new DavError(403);
    const cal = requireCalendar(me, r.calendarId);
    const body = await readXml(req);
    if (!body) throw new DavError(400);
    const wanted = wantedProps(body);
    const base = href("calendars", me, cal.id);
    const asked = (ev) => {
      const all = eventProps(ev, true);
      const { found, missing } = pick(all, wanted);
      return response(base + encodeURIComponent(nameOf(ev)), found, missing);
    };
    if (is(body, NS.C, "calendar-multiget")) {
      const out = [];
      for (const h of children(body, NS.D, "href")) {
        const path = h.text.trim().replace(/^https?:\/\/[^/]+/i, "");
        let name = null;
        if (path.startsWith(base)) {
          try {
            name = decodeURIComponent(path.slice(base.length));
          } catch {
            name = null;
          }
        }
        const ev = name && !name.includes("/") ? findByName(me, cal.id, name) : null;
        if (ev) out.push(asked(ev));
        else out.push(el(D("response"), [el(D("href"), path), el(D("status"), "HTTP/1.1 404 Not Found")]));
      }
      return sendMultistatus(res, out);
    }
    if (is(body, NS.C, "calendar-query")) {
      const filter = child(body, NS.C, "filter");
      // Only VEVENTs are stored; a query for VTODO etc. matches nothing.
      const compNames = [];
      const walk = (n) => n.children.forEach((c) => {
        if (is(c, NS.C, "comp-filter")) compNames.push(c.attrs.name);
        walk(c);
      });
      if (filter) walk(filter);
      if (compNames.some((n) => n && n !== "VCALENDAR" && n !== "VEVENT")) return sendMultistatus(res, []);
      const range = timeRange(filter);
      const out = [];
      for (const ev of eventsIn(me, cal.id)) {
        if (range) {
          const { startMs, endMs } = eventRange(ev);
          const end = endMs > startMs ? endMs : startMs + 1;
          if (range.end != null && !(startMs < range.end)) continue;
          if (range.start != null && !(end > range.start)) continue;
        }
        out.push(asked(ev));
      }
      return sendMultistatus(res, out);
    }
    throw new DavError(403, D("supported-report"));
  }

  function getEvent(req, res, r, me) {
    if (r.kind !== "event") {
      if (r.kind === "calendar") {
        // A whole-calendar download, handy for a browser or a one-off import.
        const cal = requireCalendar(me, r.calendarId);
        const bodies = eventsIn(me, cal.id).map(icsOf);
        return sendText(res, 200, mergeCalendars(bodies), { "Content-Type": "text/calendar; charset=utf-8" });
      }
      return sendText(res, 200, "Bastionary Mail CalDAV\n", { "Content-Type": "text/plain; charset=utf-8" });
    }
    requireCalendar(me, r.calendarId);
    const ev = findByName(me, r.calendarId, r.name);
    if (!ev) throw new DavError(404);
    sendText(res, 200, icsOf(ev), { "Content-Type": "text/calendar; charset=utf-8", ETag: etagOf(ev), "Cache-Control": "no-cache" });
  }

  function checkPreconditions(req, existing) {
    const ifMatch = req.headers["if-match"];
    const ifNone = req.headers["if-none-match"];
    if (ifNone === "*" && existing) throw new DavError(412);
    if (ifMatch != null) {
      if (!existing) throw new DavError(412);
      const tags = String(ifMatch).split(",").map((t) => t.trim().replace(/^W\//, ""));
      if (!tags.includes("*") && !tags.includes(etagOf(existing))) throw new DavError(412);
    }
  }

  async function put(req, res, r, me) {
    if (r.kind !== "event") throw new DavError(405);
    if (!/\.ics$/i.test(r.name) || r.name.length > 255) throw new DavError(403);
    requireCalendar(me, r.calendarId);
    const ct = String(req.headers["content-type"] ?? "text/calendar").toLowerCase();
    if (!ct.startsWith("text/calendar")) throw new DavError(415, C("supported-calendar-data"));
    const text = await readLimited(req, MAX_ICS_BYTES);
    let parsed;
    try {
      parsed = parseIcs(text);
    } catch {
      throw new DavError(400, C("valid-calendar-data"));
    }
    const groups = groupByUid(parsed.events);
    if (groups.size !== 1) throw new DavError(400, C("valid-calendar-object-resource"));
    const [[uid, g]] = groups;
    const master = g.master ?? g.instances[0];
    if (!master || typeof master.start !== "string" || Number.isNaN(Date.parse(master.start))) {
      throw new DavError(400, C("valid-calendar-object-resource"));
    }
    const existing = findByName(me, r.calendarId, r.name);
    checkPreconditions(req, existing);
    // One UID lives in one resource (RFC 4791 5.3.2.1).
    const { ids } = store.queryEventIds(me, {});
    const clash = store.getEvents(me, ids).find((e) => e.uid === uid && (!existing || e.id !== existing.id));
    if (clash) throw new DavError(409, C("no-uid-conflict"));

    const fields = g.master ? eventFieldsFromParsed(g.master, g.instances) : eventFieldsFromParsed({ ...master, recurrenceId: null });
    const status = String(master.status ?? "").toLowerCase();
    const record = {
      ...fields,
      uid,
      status: ["tentative", "confirmed", "cancelled"].includes(status) ? status : null,
      ics: text,
      davName: r.name,
    };
    let saved;
    if (existing) {
      store.updateEvent(me, existing.id, record);
      saved = store.getEvents(me, [existing.id])[0];
    } else {
      saved = store.createEvent(me, { ...record, calendarId: r.calendarId });
    }
    sendText(res, existing ? 204 : 201, "", { ETag: etagOf(saved) });
  }

  function del(req, res, r, me) {
    if (r.kind !== "event") throw new DavError(403);
    requireCalendar(me, r.calendarId);
    const ev = findByName(me, r.calendarId, r.name);
    if (!ev) throw new DavError(404);
    checkPreconditions(req, ev);
    store.destroyEvent(me, ev.id);
    sendText(res, 204, "");
  }

  const ALLOW = "OPTIONS, GET, HEAD, PUT, DELETE, PROPFIND, PROPPATCH, REPORT";

  /** Handle a request if it is ours; returns false for paths outside CalDAV. */
  return Object.assign(async function handle(req, res, path) {
    if (path === "/.well-known/caldav" || path === "/.well-known/caldav/") {
      sendText(res, 301, "", { Location: "/dav/" });
      return true;
    }
    if (path !== "/dav" && !path.startsWith("/dav/")) return false;
    if (path === "/dav") {
      sendText(res, 301, "", { Location: "/dav/" });
      return true;
    }
    try {
      if (req.method === "OPTIONS") {
        sendText(res, 200, "", { DAV: "1, 3, calendar-access", Allow: ALLOW });
        return true;
      }
      const me = await authenticate(req);
      if (!me) throw new DavError(401, null, { "WWW-Authenticate": 'Basic realm="Bastionary Mail", charset="UTF-8"' });
      const r = route(path);
      if (r.accountId && r.accountId !== me) throw new DavError(404);
      switch (req.method) {
        case "PROPFIND": await propfind(req, res, r, me); break;
        case "PROPPATCH": await proppatch(req, res, r, me); break;
        case "REPORT": await report(req, res, r, me); break;
        case "GET": case "HEAD": getEvent(req, res, r, me); break;
        case "PUT": await put(req, res, r, me); break;
        case "DELETE": del(req, res, r, me); break;
        default: throw new DavError(405, null, { Allow: ALLOW });
      }
    } catch (err) {
      if (err instanceof DavError) sendError(res, err);
      else {
        sendText(res, 500, "");
      }
    }
    return true;
  }, { forgetSignIns });
}

/** Join several VCALENDAR objects into one (for a whole-calendar download). */
export function mergeCalendars(bodies) {
  const inner = [];
  for (const b of bodies) {
    const lines = String(b).split(/\r?\n/);
    let depth = 0;
    let keep = [];
    for (const line of lines) {
      if (/^BEGIN:VCALENDAR$/i.test(line)) { depth = 1; continue; }
      if (/^END:VCALENDAR$/i.test(line)) { depth = 0; continue; }
      if (depth === 0) continue;
      if (/^BEGIN:/i.test(line)) depth += 1;
      if (depth > 1) keep.push(line);
      if (/^END:/i.test(line)) depth -= 1;
    }
    inner.push(...keep);
  }
  return ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Bastionary//Mail//EN", ...inner, "END:VCALENDAR", ""].join("\r\n");
}

