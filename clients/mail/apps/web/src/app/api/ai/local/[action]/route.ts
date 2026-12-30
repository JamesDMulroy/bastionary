import { readJsonCapped } from "@/lib/request-size-limit";
// apps/web/src/app/api/ai/local/[action]/route.ts
//
// Local AI REST endpoint — proxies summarize-thread / smart-reply /
// embed / generate / chat to the configured Ollama-compatible local
// inference endpoint. All heavy lifting lives in `@/lib/ai/local`; this
// handler is just session-gating, action routing, and JSON shape
// validation so a hostile client can't crash the proxy.
//
// Routes (POST):
//   /api/ai/local/summarize  — body: ThreadSummaryInput
//   /api/ai/local/reply      — body: SmartReplyInput
//   /api/ai/local/embed      — body: { text: string, model?: string }
//   /api/ai/local/generate   — body: LocalAiGenerateRequest
//   /api/ai/local/chat       — body: LocalAiChatRequest
//
// All inference is server-side and never leaves the operator's network;
// the local model endpoint URL is set via BASTIONARY_LOCAL_AI_URL.
//
// Created 2026-05-04 to back the Local-First AI Assistant feature.

import {
  type LocalAiChatMessage,
  type LocalAiChatRequest,
  LocalAiError,
  type LocalAiGenerateRequest,
  type SmartReplyInput,
  type ThreadSummaryInput,
  chat,
  embed,
  generate,
  resolveLocalAiConfigFromEnv,
  suggestSmartReply,
  summarizeThread,
} from "@/lib/ai/local";
import { getServerSession } from "@/lib/auth/server-session";
import { type NextRequest, NextResponse } from "next/server";

const VALID_ACTIONS = new Set(["summarize", "reply", "embed", "generate", "chat"]);

function badRequest(reason: string, status = 400): NextResponse {
  return NextResponse.json({ ok: false, error: reason }, { status });
}

function isStringArrayLike(v: unknown): v is unknown[] {
  return Array.isArray(v);
}

function validateThreadSummaryInput(
  value: unknown,
): { ok: true; input: ThreadSummaryInput } | { ok: false; reason: string } {
  if (!value || typeof value !== "object") return { ok: false, reason: "invalid_body" };
  const v = value as Record<string, unknown>;
  if (typeof v.subject !== "string") return { ok: false, reason: "invalid_subject" };
  if (!isStringArrayLike(v.messages) || v.messages.length === 0)
    return { ok: false, reason: "invalid_messages" };
  if (v.messages.length > 200) return { ok: false, reason: "too_many_messages" };
  const messages: ThreadSummaryInput["messages"] = [];
  for (const m of v.messages) {
    if (!m || typeof m !== "object") return { ok: false, reason: "invalid_message_entry" };
    const mm = m as Record<string, unknown>;
    if (typeof mm.from !== "string" || typeof mm.body !== "string") {
      return { ok: false, reason: "invalid_message_entry" };
    }
    messages.push({
      from: mm.from,
      body: mm.body,
      sentIso: typeof mm.sentIso === "string" ? mm.sentIso : undefined,
    });
  }
  const cap =
    typeof v.perMessageCharCap === "number" && Number.isFinite(v.perMessageCharCap)
      ? v.perMessageCharCap
      : undefined;
  return { ok: true, input: { subject: v.subject, messages, perMessageCharCap: cap } };
}

function validateSmartReplyInput(
  value: unknown,
): { ok: true; input: SmartReplyInput } | { ok: false; reason: string } {
  if (!value || typeof value !== "object") return { ok: false, reason: "invalid_body" };
  const v = value as Record<string, unknown>;
  if (typeof v.incomingBody !== "string" || v.incomingBody.length === 0)
    return { ok: false, reason: "invalid_incoming_body" };
  const intent = v.intent;
  if (
    intent !== undefined &&
    intent !== "agree" &&
    intent !== "decline" &&
    intent !== "ack" &&
    intent !== "free"
  ) {
    return { ok: false, reason: "invalid_intent" };
  }
  return {
    ok: true,
    input: {
      incomingBody: v.incomingBody,
      fromDisplayName: typeof v.fromDisplayName === "string" ? v.fromDisplayName : undefined,
      intent: intent as SmartReplyInput["intent"] | undefined,
    },
  };
}

function validateChatRequest(
  value: unknown,
): { ok: true; req: LocalAiChatRequest } | { ok: false; reason: string } {
  if (!value || typeof value !== "object") return { ok: false, reason: "invalid_body" };
  const v = value as Record<string, unknown>;
  if (!Array.isArray(v.messages) || v.messages.length === 0)
    return { ok: false, reason: "invalid_messages" };
  const messages: LocalAiChatMessage[] = [];
  for (const m of v.messages) {
    if (!m || typeof m !== "object") return { ok: false, reason: "invalid_message_entry" };
    const mm = m as Record<string, unknown>;
    if (mm.role !== "system" && mm.role !== "user" && mm.role !== "assistant") {
      return { ok: false, reason: "invalid_role" };
    }
    if (typeof mm.content !== "string") return { ok: false, reason: "invalid_content" };
    messages.push({ role: mm.role, content: mm.content });
  }
  return {
    ok: true,
    req: {
      messages,
      model: typeof v.model === "string" ? v.model : undefined,
      temperature: typeof v.temperature === "number" ? v.temperature : undefined,
      maxTokens: typeof v.maxTokens === "number" ? v.maxTokens : undefined,
    },
  };
}

export async function POST(
  request: NextRequest,
  ctx: { params: Promise<{ action: string }> },
): Promise<NextResponse> {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ ok: false, error: "unauthorized" }, { status: 401 });

  const params = await ctx.params;
  const action = params.action;
  if (!VALID_ACTIONS.has(action)) return badRequest("unknown_action", 404);

  let body: unknown;
  try {
    body = await readJsonCapped(request);
  } catch {
    return badRequest("invalid_json");
  }

  const config = resolveLocalAiConfigFromEnv();

  try {
    if (action === "summarize") {
      const v = validateThreadSummaryInput(body);
      if (!v.ok) return badRequest(v.reason);
      const out = await summarizeThread(config, v.input);
      return NextResponse.json({
        ok: true,
        summary: out.text,
        model: out.model,
        durationMs: out.durationMs,
      });
    }

    if (action === "reply") {
      const v = validateSmartReplyInput(body);
      if (!v.ok) return badRequest(v.reason);
      const out = await suggestSmartReply(config, v.input);
      return NextResponse.json({ ok: true, suggestion: out.body, intent: out.intent });
    }

    if (action === "embed") {
      if (!body || typeof body !== "object") return badRequest("invalid_body");
      const b = body as { text?: unknown; model?: unknown };
      if (typeof b.text !== "string" || b.text.length === 0) return badRequest("invalid_text");
      const out = await embed(config, {
        text: b.text,
        model: typeof b.model === "string" ? b.model : undefined,
      });
      return NextResponse.json({
        ok: true,
        vector: out.vector,
        dimensions: out.dimensions,
        model: out.model,
      });
    }

    if (action === "generate") {
      if (!body || typeof body !== "object") return badRequest("invalid_body");
      const b = body as Partial<LocalAiGenerateRequest> & Record<string, unknown>;
      if (typeof b.prompt !== "string" || b.prompt.length === 0)
        return badRequest("invalid_prompt");
      const out = await generate(config, {
        prompt: b.prompt,
        model: typeof b.model === "string" ? b.model : undefined,
        system: typeof b.system === "string" ? b.system : undefined,
        temperature: typeof b.temperature === "number" ? b.temperature : undefined,
        maxTokens: typeof b.maxTokens === "number" ? b.maxTokens : undefined,
      });
      return NextResponse.json({
        ok: true,
        text: out.text,
        model: out.model,
        durationMs: out.durationMs,
      });
    }

    if (action === "chat") {
      const v = validateChatRequest(body);
      if (!v.ok) return badRequest(v.reason);
      const out = await chat(config, v.req);
      return NextResponse.json({
        ok: true,
        text: out.text,
        model: out.model,
        durationMs: out.durationMs,
      });
    }
  } catch (err) {
    if (err instanceof LocalAiError) {
      const status =
        err.kind === "transport" || err.kind === "timeout"
          ? 502
          : err.kind === "config"
            ? 500
            : 502;
      return NextResponse.json({ ok: false, error: err.kind }, { status });
    }
    return NextResponse.json(
      { ok: false, error: "internal_error" },
      { status: 500 },
    );
  }

  // unreachable
  return badRequest("unhandled_action", 500);
}
