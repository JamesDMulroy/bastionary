/** Error returned by the Bastionary access API. */
export class BastionaryError extends Error {
  constructor(status, code, message, errors = []) {
    super(message);
    this.name = "BastionaryError";
    this.status = status;
    this.code = code;
    this.errors = errors;
  }
}

/**
 * Run a fetch and read its answer, turning network failures and timeouts
 * into BastionaryError (status 0) so callers only handle one error type.
 */
export async function fetchOrThrow(fetchImpl, url, init, read) {
  try {
    const res = await fetchImpl(url, init);
    return { res, value: await read(res) };
  } catch (err) {
    if (err instanceof BastionaryError) throw err;
    const timedOut = err?.name === "TimeoutError" || err?.name === "AbortError";
    const wrapped = new BastionaryError(0, timedOut ? "timeout" : "network_error",
      timedOut ? "request timed out" : "could not reach the server");
    wrapped.cause = err;
    throw wrapped;
  }
}

const defined = (entries) => Object.fromEntries(entries.filter(([, value]) => value !== undefined && value !== null));
const iso = (value) => value instanceof Date ? value.toISOString() : value;

/** Client for Bastionary's access API. */
export class BastionaryClient {
  #baseUrl;
  #headers;
  #fetch;
  #timeoutMs;

  constructor(baseUrl, { apiKey, token, fetch: fetchImpl, timeoutMs = 10000 } = {}) {
    if (!/^https?:\/\//.test(baseUrl)) throw new TypeError("baseUrl must use http or https");
    if (apiKey !== undefined && token !== undefined) throw new TypeError("apiKey and token are mutually exclusive");
    let end = baseUrl.length;
    while (end > 0 && baseUrl[end - 1] === "/") end -= 1;
    this.#baseUrl = baseUrl.slice(0, end);
    this.#headers = { "Content-Type": "application/json", Accept: "application/json" };
    if (apiKey !== undefined) this.#headers["X-API-Key"] = apiKey;
    if (token !== undefined) this.#headers.Authorization = `Bearer ${token}`;
    this.#fetch = (fetchImpl ?? globalThis.fetch).bind(globalThis);
    this.#timeoutMs = timeoutMs;
  }

  async #call(method, path, payload) {
    const init = { method, headers: this.#headers, redirect: "error" };
    if (payload !== undefined) init.body = JSON.stringify(payload);
    if (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function") init.signal = AbortSignal.timeout(this.#timeoutMs);
    const { res, value: text } = await fetchOrThrow(this.#fetch, `${this.#baseUrl}/api${path}`, init, (r) => r.text());
    let body;
    try { body = text ? JSON.parse(text) : {}; } catch { throw new BastionaryError(res.status, "bad_response", "response was not JSON"); }
    if (body === null || typeof body !== "object") body = {};
    const good = res.status >= 200 && res.status < 300;
    if (body.ok === false) throw new BastionaryError(res.status, body.error?.code ?? `http_${res.status}`, body.error?.message ?? "request failed");
    if (!good && body.detail && Array.isArray(body.errors)) throw Object.assign(new BastionaryError(res.status, "validation_error", body.detail), { errors: body.errors });
    if (!good && typeof body.detail === "string" && body.detail) throw new BastionaryError(res.status, `http_${res.status}`, body.detail);
    if (!good) throw new BastionaryError(res.status, `http_${res.status}`, "request failed");
    return body.ok === true ? body.data : body;
  }

  /** Check whether a subject may perform an action on a resource. */
  check(subject, action, resource, { namespace = "default", context, contextTuples } = {}) {
    return this.#call("POST", "/authz/v1/check", defined([["subject", subject], ["action", action], ["resource", resource], ["namespace", namespace], ["context", context], ["context_tuples", contextTuples]]));
  }

  /** Check multiple subject, action, and resource combinations. */
  batchCheck(checks) { return this.#call("POST", "/authz/v1/batch-check", { checks }); }

  /** List objects accessible to a subject. */
  async listObjects(subject, relation, objectType, { namespace = "default", limit } = {}) {
    const data = await this.#call("POST", "/authz/v1/list-objects", defined([["subject", subject], ["relation", relation], ["object_type", objectType], ["namespace", namespace], ["limit", limit]]));
    return data.objects;
  }

  /** Write a relationship tuple. */
  writeTuple(options) { return this.#call("POST", "/fga/write", this.#tuple(options, true)); }

  /** Delete a relationship tuple. */
  deleteTuple(options) { return this.#call("POST", "/fga/delete", this.#tuple(options)); }

  /** Read relationship tuples. */
  readTuples({ namespace = "default", objectType, objectId, relation, subjectType, subjectId, limit, cursor, includeInactive } = {}) {
    return this.#call("POST", "/fga/read", defined([["object_type", objectType], ["object_id", objectId], ["relation", relation], ["subject_type", subjectType], ["subject_id", subjectId], ["namespace", namespace], ["limit", limit], ["cursor", cursor], ["include_inactive", includeInactive]]));
  }

  /** Fetch the authorization model. */
  getModel({ namespace = "default" } = {}) { return this.#call("GET", `/fga/model?namespace=${encodeURIComponent(namespace)}`); }

  /** Replace the authorization model. */
  putModel(dsl, { namespace = "default", notes } = {}) { return this.#call("PUT", "/fga/model", defined([["dsl", dsl], ["namespace", namespace], ["notes", notes]])); }

  /** Validate an authorization model without saving it. */
  validateModel(dsl) { return this.#call("POST", "/fga/model/validate", { dsl }); }

  #tuple({ objectType, objectId, relation, subjectType, subjectId, subjectRelation, namespace = "default", startsAt, expiresAt }, withDates = false) {
    return defined([["object_type", objectType], ["object_id", objectId], ["relation", relation], ["subject_type", subjectType], ["subject_id", subjectId], ["subject_relation", subjectRelation], ["namespace", namespace], ["starts_at", withDates ? iso(startsAt) : undefined], ["expires_at", withDates ? iso(expiresAt) : undefined]]);
  }
}

export { KeepClient } from "./keep.js";
