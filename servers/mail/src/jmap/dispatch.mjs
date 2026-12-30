// JMAP request → response dispatch envelope (RFC 8620 §3.3–3.7) — pure, handler-injected.
//
// Parses a JMAP request { using, methodCalls: [[name, args, callId], ...] }, runs each
// call through an injected handler map, resolves result back-references (§3.7) between
// calls, and builds { methodResponses: [[name, result, callId], ...] }. Method-level
// failures never throw the whole batch — they become an `error` response for that call.
// No I/O here (handlers own storage), so it's fully unit-testable.

/** Evaluate a JMAP-flavored JSON Pointer, supporting the `/*` array-map wildcard. */
function evalPointer(value, path) {
  if (path === "" || path === "/") return value;
  const tokens = path.split("/").slice(1).map((t) => t.replace(/~1/g, "/").replace(/~0/g, "~"));
  const walk = (cur, i) => {
    if (i >= tokens.length) return cur;
    const tok = tokens[i];
    if (tok === "*") {
      if (!Array.isArray(cur)) throw new Error("invalidResultReference");
      const out = [];
      for (const el of cur) {
        const r = walk(el, i + 1);
        if (Array.isArray(r)) out.push(...r);
        else out.push(r);
      }
      return out;
    }
    if (cur == null || typeof cur !== "object") throw new Error("invalidResultReference");
    return walk(cur[tok], i + 1);
  };
  return walk(value, 0);
}

/** Resolve a single ResultReference {resultOf, name, path} against prior responses. */
function resolveRef(ref, priorByCallId) {
  const prior = priorByCallId.get(ref.resultOf);
  if (!prior || prior.name !== ref.name) throw new Error("invalidResultReference");
  return evalPointer(prior.result, ref.path ?? "");
}

/** Replace `#key` back-reference args with their resolved values. Pure (returns a copy). */
function resolveArgs(args, priorByCallId) {
  if (!args || typeof args !== "object") return args ?? {};
  const out = {};
  for (const [k, v] of Object.entries(args)) {
    if (k.startsWith("#")) {
      out[k.slice(1)] = resolveRef(v, priorByCallId);
    } else {
      out[k] = v;
    }
  }
  return out;
}

/**
 * @param {{using?: string[], methodCalls: [string, object, string][]}} request
 * @param {Record<string, (args: object, ctx: object) => (object|Promise<object>)>} handlers
 * @param {object} [ctx]
 * @returns {Promise<{methodResponses: [string, object, string][]}>}
 */
export async function dispatch(request, handlers, ctx = {}) {
  const calls = Array.isArray(request?.methodCalls) ? request.methodCalls : [];
  const methodResponses = [];
  const priorByCallId = new Map(); // callId -> { name, result } (last write wins)

  for (const call of calls) {
    if (!Array.isArray(call) || call.length < 3) {
      methodResponses.push(["error", { type: "invalidArguments" }, "?"]);
      continue;
    }
    const [name, rawArgs, callId] = call;
    const handler = handlers[name];
    if (typeof handler !== "function") {
      methodResponses.push(["error", { type: "unknownMethod" }, callId]);
      continue;
    }
    let args;
    try {
      args = resolveArgs(rawArgs, priorByCallId);
    } catch {
      methodResponses.push(["error", { type: "invalidResultReference" }, callId]);
      continue;
    }
    try {
      const result = await handler(args, ctx);
      methodResponses.push([name, result, callId]);
      priorByCallId.set(callId, { name, result });
    } catch (err) {
      const type = err && typeof err.jmapErrorType === "string" ? err.jmapErrorType : "serverFail";
      methodResponses.push(["error", { type }, callId]);
    }
  }

  return { methodResponses };
}

/** Helper for handlers to raise a typed JMAP method error. */
export function jmapError(type) {
  const e = new Error(type);
  e.jmapErrorType = type;
  return e;
}
