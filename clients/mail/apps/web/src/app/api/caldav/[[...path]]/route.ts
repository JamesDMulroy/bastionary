// apps/web/src/app/api/caldav/[[...path]]/route.ts
//
// CalDAV (RFC 4791) entry-point. Mounts the CalDAV verb handlers from
// `@/lib/caldav/server` underneath `/api/caldav/...` so iOS Calendar,
// macOS Calendar, DAVx5 (Android), and desktop calendar clients can all
// auto-discover + sync per-mailbox calendars.
//
// Next.js App Router only allows the standard HTTP verbs as named
// exports (GET / POST / PUT / DELETE / PATCH / HEAD / OPTIONS). The
// non-standard CalDAV verbs PROPFIND and REPORT are tunneled through
// POST using the `X-CalDAV-Method` header, which `apps/web/src/proxy
// .ts` rewrites incoming real PROPFIND/REPORT requests into. Real
// CalDAV clients on the wire continue to send PROPFIND/REPORT and
// see the proxy-rewritten responses transparently.
//
// Auth: any verb requires an active OIDC session. The session's `sub`
// becomes the CalDAV principal id, so a tenant cannot read another
// tenant's calendar collection by URL guessing — store implementations
// key everything by ownerId.
//
// Created 2026-05-04 to back the [PLANNED] CalDAV Calendar Bridge
// feature in FEATURES.md.

import { BodyTooLargeError, readBodyCapped } from "@/lib/request-size-limit";
import { getServerSession } from "@/lib/auth/server-session";
import {
  type CalDavRequestContext,
  type CalDavResponse,
  InMemoryCalDavStore,
  handleDelete,
  handleOptions,
  handlePropfind,
  handlePut,
  handleReport,
  parseCalDavPath,
} from "@/lib/caldav/server";
import { type NextRequest, NextResponse } from "next/server";

// Per-process reference store. Production deploys swap this for a
// persistent adapter; we deliberately don't hide a global behind a
// factory because the route is only one of two callers.
const store = new InMemoryCalDavStore();

const CALDAV_ROOT = "/api/caldav";

interface RouteContext {
  params: Promise<{ path?: string[] }>;
}

async function resolveContext(
  request: NextRequest,
  ctx: RouteContext,
): Promise<{
  auth: CalDavRequestContext | null;
  pathSegments: string[];
}> {
  const session = await getServerSession(request);
  const params = await ctx.params;
  const segments = params.path ?? [];
  if (!session) {
    return { auth: null, pathSegments: segments };
  }
  return {
    auth: {
      ownerId: session.user.subject,
      rootHref: CALDAV_ROOT,
    },
    pathSegments: segments,
  };
}

function unauthorized(): NextResponse {
  return NextResponse.json({ error: "unauthorized" }, { status: 401 });
}

function toNextResponse(r: CalDavResponse): NextResponse {
  const headers = new Headers(r.headers);
  return new NextResponse(r.body ?? null, { status: r.status, headers });
}

export async function OPTIONS() {
  const r = handleOptions();
  return toNextResponse(r);
}

// A calendar object or REPORT query is small; 2 MB is far above any real one.
const CALDAV_BODY_LIMIT = 2 * 1024 * 1024;

async function readCalDavBody(request: NextRequest): Promise<string | null> {
  try {
    return await readBodyCapped(request, CALDAV_BODY_LIMIT);
  } catch (err) {
    if (err instanceof BodyTooLargeError) return null;
    throw err;
  }
}

function tooLarge(): NextResponse {
  return NextResponse.json({ error: "payload_too_large" }, { status: 413 });
}

export async function POST(request: NextRequest, ctx: RouteContext): Promise<NextResponse> {
  // CalDAV PROPFIND/REPORT tunnel. The proxy in `apps/web/src/proxy
  // .ts` rewrites real PROPFIND/REPORT verbs into POST + this header
  // so we can stay within the App Router's allowed-export set.
  const tunneledMethod = request.headers.get("x-caldav-method")?.toUpperCase() ?? "";
  const { auth, pathSegments } = await resolveContext(request, ctx);
  if (!auth) return unauthorized();

  if (tunneledMethod === "PROPFIND") {
    const depth = request.headers.get("depth");
    const r = await handlePropfind(auth, store, parseCalDavPath(pathSegments.join("/")), depth);
    return toNextResponse(r);
  }
  if (tunneledMethod === "REPORT") {
    const body = await readCalDavBody(request);
    if (body === null) return tooLarge();
    const r = await handleReport(auth, store, parseCalDavPath(pathSegments.join("/")), body);
    return toNextResponse(r);
  }
  return NextResponse.json({ error: "method_not_allowed" }, { status: 405 });
}

export async function PUT(request: NextRequest, ctx: RouteContext): Promise<NextResponse> {
  const { auth, pathSegments } = await resolveContext(request, ctx);
  if (!auth) return unauthorized();
  const body = await readCalDavBody(request);
  if (body === null) return tooLarge();
  const ifMatch = request.headers.get("if-match");
  const r = await handlePut(auth, store, parseCalDavPath(pathSegments.join("/")), body, ifMatch);
  return toNextResponse(r);
}

export async function DELETE(request: NextRequest, ctx: RouteContext): Promise<NextResponse> {
  const { auth, pathSegments } = await resolveContext(request, ctx);
  if (!auth) return unauthorized();
  const r = await handleDelete(auth, store, parseCalDavPath(pathSegments.join("/")));
  return toNextResponse(r);
}

export async function GET(request: NextRequest, ctx: RouteContext): Promise<NextResponse> {
  const { auth, pathSegments } = await resolveContext(request, ctx);
  if (!auth) return unauthorized();
  const segments = parseCalDavPath(pathSegments.join("/"));
  if (segments.length !== 2) {
    return NextResponse.json({ error: "not_found" }, { status: 404 });
  }
  const obj = await store.getObject(auth.ownerId, segments[0], segments[1]);
  if (!obj) return NextResponse.json({ error: "not_found" }, { status: 404 });
  return new NextResponse(obj.icalendar, {
    status: 200,
    headers: {
      "Content-Type": "text/calendar; charset=utf-8",
      ETag: obj.etag,
    },
  });
}
