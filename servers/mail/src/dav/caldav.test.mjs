import assert from "node:assert/strict";
import { test } from "node:test";
import { createServer } from "node:http";
import { createJmapApp } from "../server.mjs";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createAppPassword } from "../auth/appPassword.mjs";
import { parseXml, child, children, NS, el, multistatus } from "./xml.mjs";
import { eventToIcs } from "../calendar/eventIcs.mjs";
import { parseIcs } from "../calendar/ics.mjs";
import { eventFieldsFromParsed, groupByUid } from "../calendar/eventFields.mjs";

const EMAIL = "ada@example.test";

async function start() {
  const store = createMemoryStore();
  store.createAccount({ id: "acc1", email: EMAIL });
  store.createAccount({ id: "acc2", email: "bob@example.test" });
  const cal = store.createCalendar("acc1", { name: "Personal", isDefault: true });
  const { secret } = createAppPassword(store, "acc1", "phone");
  const app = createJmapApp({ store, resolveToken: (t) => (t === "tok1" ? "acc1" : null) });
  const server = createServer((req, res) => { app(req, res); });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${server.address().port}`;
  const basic = "Basic " + Buffer.from(`${EMAIL}:${secret}`).toString("base64");
  const dav = (method, path, { body, headers = {}, auth = basic } = {}) =>
    fetch(base + path, { method, body, redirect: "manual", headers: { ...(auth ? { Authorization: auth } : {}), ...headers } });
  return { store, cal, base, dav, basic, close: () => new Promise((r) => server.close(r)) };
}

const ICS = (uid, summary = "Lunch", extra = "") => [
  "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Test//EN",
  "BEGIN:VEVENT", `UID:${uid}`, "DTSTAMP:20260101T000000Z",
  "DTSTART:20260310T120000Z", "DTEND:20260310T130000Z", `SUMMARY:${summary}`, ...(extra ? [extra] : []),
  "END:VEVENT", "END:VCALENDAR", "",
].join("\r\n");

const hrefs = (xml) => children(parseXml(xml), NS.D, "response")
  .map((r) => child(r, NS.D, "href").text);

test("well-known redirects and OPTIONS advertises calendar-access", async () => {
  const t = await start();
  try {
    const r = await t.dav("GET", "/.well-known/caldav", { auth: null });
    assert.equal(r.status, 301);
    assert.equal(r.headers.get("location"), "/dav/");
    const o = await t.dav("OPTIONS", "/dav/", { auth: null });
    assert.match(o.headers.get("dav"), /calendar-access/);
  } finally { await t.close(); }
});

test("sign-in: no or wrong credentials get 401 Basic; app password and Bearer work", async () => {
  const t = await start();
  try {
    const none = await t.dav("PROPFIND", "/dav/", { auth: null });
    assert.equal(none.status, 401);
    assert.match(none.headers.get("www-authenticate"), /^Basic/);
    const bad = await t.dav("PROPFIND", "/dav/", { auth: "Basic " + Buffer.from(`${EMAIL}:wrong`).toString("base64") });
    assert.equal(bad.status, 401);
    const ok = await t.dav("PROPFIND", "/dav/", { headers: { Depth: "0" } });
    assert.equal(ok.status, 207);
    assert.match(await ok.text(), /\/dav\/principals\/acc1\//);
    const bearer = await t.dav("PROPFIND", "/dav/", { auth: "Bearer tok1", headers: { Depth: "0" } });
    assert.equal(bearer.status, 207);
  } finally { await t.close(); }
});

test("repeated wrong passwords from one address are limited with 429", async () => {
  const t = await start();
  try {
    const wrong = "Basic " + Buffer.from(`${EMAIL}:${"a".repeat(16)}`).toString("base64");
    for (let i = 0; i < 10; i++) assert.equal((await t.dav("PROPFIND", "/dav/", { auth: wrong })).status, 401);
    const r = await t.dav("PROPFIND", "/dav/", { auth: wrong });
    assert.equal(r.status, 429);
    assert.ok(Number(r.headers.get("retry-after")) > 0);
  } finally { await t.close(); }
});

test("another account's paths answer 404", async () => {
  const t = await start();
  try {
    const r = await t.dav("PROPFIND", "/dav/calendars/acc2/", { headers: { Depth: "1" } });
    assert.equal(r.status, 404);
  } finally { await t.close(); }
});

test("discovery: principal names the home; home lists calendars with a ctag", async () => {
  const t = await start();
  try {
    const p = await t.dav("PROPFIND", "/dav/principals/acc1/", {
      headers: { Depth: "0", "Content-Type": "application/xml" },
      body: `<?xml version="1.0"?><d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><c:calendar-home-set/><c:calendar-user-address-set/><d:foo/></d:prop></d:propfind>`,
    });
    const px = await p.text();
    assert.match(px, /<cal:calendar-home-set><d:href>\/dav\/calendars\/acc1\/<\/d:href>/);
    assert.match(px, /mailto:ada@example.test/);
    assert.match(px, /404 Not Found/); // d:foo
    const h = await t.dav("PROPFIND", "/dav/calendars/acc1/", { headers: { Depth: "1" } });
    const hx = await h.text();
    assert.deepEqual(hrefs(hx), ["/dav/calendars/acc1/", `/dav/calendars/acc1/${t.cal.id}/`]);
    assert.match(hx, /<cal:calendar\/>/);
    assert.match(hx, /<cs:getctag>[0-9a-f]{40}<\/cs:getctag>/);
  } finally { await t.close(); }
});

test("PUT creates, GET returns it with the same ETag, If-None-Match:* stops a duplicate", async () => {
  const t = await start();
  try {
    const path = `/dav/calendars/acc1/${t.cal.id}/lunch.ics`;
    const put = await t.dav("PUT", path, { body: ICS("u-1"), headers: { "Content-Type": "text/calendar", "If-None-Match": "*" } });
    assert.equal(put.status, 201);
    const etag = put.headers.get("etag");
    assert.match(etag, /^"[0-9a-f]{40}"$/);
    const get = await t.dav("GET", path);
    assert.equal(get.status, 200);
    assert.equal(get.headers.get("etag"), etag);
    assert.match(await get.text(), /SUMMARY:Lunch/);
    const again = await t.dav("PUT", path, { body: ICS("u-1"), headers: { "Content-Type": "text/calendar", "If-None-Match": "*" } });
    assert.equal(again.status, 412);
    // The event is visible to JMAP with its fields, without the CalDAV-only ones.
    const { ids } = t.store.queryEventIds("acc1", {});
    const [ev] = t.store.getEvents("acc1", ids);
    assert.equal(ev.title, "Lunch");
    assert.equal(ev.uid, "u-1");
    assert.equal(ev.duration, "PT1H");
  } finally { await t.close(); }
});

test("PUT update needs the current ETag; a stale one gets 412", async () => {
  const t = await start();
  try {
    const path = `/dav/calendars/acc1/${t.cal.id}/e.ics`;
    const first = await t.dav("PUT", path, { body: ICS("u-2"), headers: { "Content-Type": "text/calendar" } });
    const etag = first.headers.get("etag");
    const upd = await t.dav("PUT", path, { body: ICS("u-2", "Dinner"), headers: { "Content-Type": "text/calendar", "If-Match": etag } });
    assert.equal(upd.status, 204);
    assert.notEqual(upd.headers.get("etag"), etag);
    const stale = await t.dav("PUT", path, { body: ICS("u-2", "Brunch"), headers: { "Content-Type": "text/calendar", "If-Match": etag } });
    assert.equal(stale.status, 412);
  } finally { await t.close(); }
});

test("PUT refuses bad data, two UIDs, and a UID already stored elsewhere", async () => {
  const t = await start();
  try {
    const base = `/dav/calendars/acc1/${t.cal.id}/`;
    const h = { "Content-Type": "text/calendar" };
    const junk = await t.dav("PUT", base + "x.ics", { body: "BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n", headers: h });
    assert.equal(junk.status, 400);
    const two = ICS("a").replace("END:VCALENDAR", ICS("b").split("PRODID:-//Test//EN\r\n")[1].replace("END:VCALENDAR\r\n", "") + "END:VCALENDAR");
    assert.equal((await t.dav("PUT", base + "two.ics", { body: two, headers: h })).status, 400);
    assert.equal((await t.dav("PUT", base + "one.ics", { body: ICS("same"), headers: h })).status, 201);
    const clash = await t.dav("PUT", base + "other.ics", { body: ICS("same"), headers: h });
    assert.equal(clash.status, 409);
    assert.match(await clash.text(), /no-uid-conflict/);
  } finally { await t.close(); }
});

test("REPORT multiget and time-range query return calendar-data", async () => {
  const t = await start();
  try {
    const base = `/dav/calendars/acc1/${t.cal.id}/`;
    const h = { "Content-Type": "text/calendar" };
    await t.dav("PUT", base + "march.ics", { body: ICS("m"), headers: h });
    await t.dav("PUT", base + "may.ics", { body: ICS("y").replace(/20260310/g, "20260510"), headers: h });
    const mg = await t.dav("REPORT", base, {
      headers: { Depth: "1", "Content-Type": "application/xml" },
      body: `<c:calendar-multiget xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:getetag/><c:calendar-data/></d:prop><d:href>${base}march.ics</d:href><d:href>${base}gone.ics</d:href></c:calendar-multiget>`,
    });
    const mx = await mg.text();
    assert.equal(mg.status, 207);
    assert.match(mx, /UID:m/);
    assert.match(mx, /gone\.ics<\/d:href><d:status>HTTP\/1.1 404/);
    const q = await t.dav("REPORT", base, {
      headers: { Depth: "1", "Content-Type": "application/xml" },
      body: `<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:getetag/></d:prop><c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT"><c:time-range start="20260501T000000Z" end="20260601T000000Z"/></c:comp-filter></c:comp-filter></c:filter></c:calendar-query>`,
    });
    assert.deepEqual(hrefs(await q.text()), [base + "may.ics"]);
    const todo = await t.dav("REPORT", base, {
      headers: { Depth: "1" },
      body: `<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:getetag/></d:prop><c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VTODO"/></c:comp-filter></c:filter></c:calendar-query>`,
    });
    assert.deepEqual(hrefs(await todo.text()), []);
  } finally { await t.close(); }
});

test("an event made in webmail (JMAP) syncs out as ICS; ctag changes; DELETE removes", async () => {
  const t = await start();
  try {
    const before = await (await t.dav("PROPFIND", `/dav/calendars/acc1/${t.cal.id}/`, { headers: { Depth: "0" } })).text();
    const ev = t.store.createEvent("acc1", { calendarId: t.cal.id, uid: "web-1", title: "Standup", start: "2026-03-11T09:00:00Z", duration: "PT15M" });
    const list = await (await t.dav("PROPFIND", `/dav/calendars/acc1/${t.cal.id}/`, { headers: { Depth: "1" } })).text();
    const ctag = (x) => /<cs:getctag>([^<]+)</.exec(x)[1];
    assert.notEqual(ctag(list), ctag(before));
    const path = `/dav/calendars/acc1/${t.cal.id}/${ev.id}.ics`;
    assert.ok(hrefs(list).includes(path));
    const body = await (await t.dav("GET", path)).text();
    assert.match(body, /UID:web-1/);
    assert.match(body, /DURATION:PT15M/);
    assert.equal((await t.dav("DELETE", path, { headers: { "If-Match": '"nope"' } })).status, 412);
    assert.equal((await t.dav("DELETE", path)).status, 204);
    assert.equal((await t.dav("GET", path)).status, 404);
  } finally { await t.close(); }
});

test("PROPPATCH renames and recolours; an unknown property fails the whole update", async () => {
  const t = await start();
  try {
    const path = `/dav/calendars/acc1/${t.cal.id}/`;
    const body = (props) => `<d:propertyupdate xmlns:d="DAV:" xmlns:a="http://apple.com/ns/ical/"><d:set><d:prop>${props}</d:prop></d:set></d:propertyupdate>`;
    const ok = await t.dav("PROPPATCH", path, { body: body(`<d:displayname>Work</d:displayname><a:calendar-color>#112233</a:calendar-color>`) });
    assert.equal(ok.status, 207);
    assert.match(await ok.text(), /200 OK/);
    assert.equal(t.store.getCalendar("acc1", t.cal.id).name, "Work");
    assert.equal(t.store.getCalendar("acc1", t.cal.id).color, "#112233");
    const bad = await t.dav("PROPPATCH", path, { body: body(`<d:displayname>Nope</d:displayname><d:x-other>1</d:x-other>`) });
    const bx = await bad.text();
    assert.match(bx, /403 Forbidden/);
    assert.match(bx, /424 Failed Dependency/);
    assert.equal(t.store.getCalendar("acc1", t.cal.id).name, "Work");
  } finally { await t.close(); }
});

test("xml reader refuses DOCTYPE and resolves namespaces; writer escapes", () => {
  assert.throws(() => parseXml('<!DOCTYPE x [<!ENTITY a "b">]><x/>'));
  const doc = parseXml(`<a:x xmlns:a="DAV:"><a:y attr="1 &amp; 2">t &lt; u</a:y></a:x>`);
  const y = child(doc, NS.D, "y");
  assert.equal(y.text, "t < u");
  assert.equal(y.attrs.attr, "1 & 2");
  assert.equal(el(`{${NS.D}}displayname`, "<b>"), "<d:displayname>&lt;b&gt;</d:displayname>");
  assert.match(multistatus([]), /^<\?xml/);
});

test("eventToIcs round-trips a repeating event with an override through parseIcs", () => {
  const ev = {
    id: "e1", uid: "r-1", title: "Gym; late", start: "2026-03-02T18:00:00", timeZone: "America/Toronto",
    duration: "PT1H", isAllDay: false, status: "confirmed", sequence: 2, participants: {},
    recurrenceRules: [{ "@type": "RecurrenceRule", frequency: "weekly", byDay: [{ "@type": "NDay", day: "mo" }], count: 10 }],
    recurrenceOverrides: { "2026-03-09T18:00:00": { excluded: true }, "2026-03-16T18:00:00": { title: "Gym moved", start: "2026-03-16T19:00:00" } },
  };
  const ics = eventToIcs(ev);
  assert.equal(eventToIcs(ev), ics); // stable, so the ETag is stable
  const groups = groupByUid(parseIcs(ics).events);
  const g = groups.get("r-1");
  const f = eventFieldsFromParsed(g.master, g.instances);
  assert.equal(f.title, "Gym; late");
  assert.equal(f.timeZone, "America/Toronto");
  assert.equal(f.duration, "PT1H");
  assert.equal(f.recurrenceRules[0].frequency, "weekly");
  assert.equal(f.recurrenceRules[0].count, 10);
  assert.deepEqual(f.recurrenceOverrides["2026-03-09T18:00:00"], { excluded: true });
  assert.equal(f.recurrenceOverrides["2026-03-16T18:00:00"].title, "Gym moved");
});

test("app passwords: create shows the secret once, list hides it, delete stops CalDAV sign-in at once", async () => {
  const t = await start();
  try {
    const H = { Authorization: "Bearer tok1", "Content-Type": "application/json" };
    assert.equal((await fetch(`${t.base}/account/app-passwords`)).status, 401);
    const made = await fetch(`${t.base}/account/app-passwords`, { method: "POST", headers: H, body: JSON.stringify({ label: "iPhone" }) });
    assert.equal(made.status, 201);
    const rec = await made.json();
    assert.equal(rec.label, "iPhone");
    assert.equal(typeof rec.secret, "string");
    const list = await (await fetch(`${t.base}/account/app-passwords`, { headers: H })).json();
    assert.equal(list.list.length, 2);
    assert.ok(list.list.every((p) => !("secret" in p) && !("hash" in p)));
    const auth = "Basic " + Buffer.from(`${EMAIL}:${rec.secret}`).toString("base64");
    assert.equal((await t.dav("PROPFIND", "/dav/", { auth, headers: { Depth: "0" } })).status, 207);
    const del = await fetch(`${t.base}/account/app-passwords/${encodeURIComponent(rec.id)}`, { method: "DELETE", headers: H });
    assert.equal(del.status, 200);
    assert.equal((await t.dav("PROPFIND", "/dav/", { auth, headers: { Depth: "0" } })).status, 401);
  } finally { await t.close(); }
});
