import { BastionaryError, fetchOrThrow } from "./index.js";

const segment = (name) => {
  if (typeof name !== "string" || !name || name.includes("/") || name === "." || name === "..") throw new TypeError("invalid path segment");
  return encodeURIComponent(name);
};
const keyPath = (key) => { if (typeof key !== "string") throw new TypeError("invalid key"); return key.split("/").map(segment).join("/"); };

/** Client for Bastionary Keep. */
export class KeepClient {
  #baseUrl;
  #headers;
  #fetch;
  #timeoutMs;

  constructor(baseUrl, { apiKey, token, tenant, fetch: fetchImpl, timeoutMs = 10000 } = {}) {
    if (typeof baseUrl !== "string" || !/^https?:\/\//.test(baseUrl)) throw new TypeError("baseUrl must use http or https");
    if (apiKey !== undefined && token !== undefined) throw new TypeError("apiKey and token are mutually exclusive");
    let end = baseUrl.length;
    while (end > 0 && baseUrl[end - 1] === "/") end -= 1;
    this.#baseUrl = baseUrl.slice(0, end);
    this.#headers = { Accept: "application/json" };
    if (apiKey !== undefined) this.#headers["X-API-Key"] = apiKey;
    if (token !== undefined) this.#headers.Authorization = `Bearer ${token}`;
    this.#fetch = (fetchImpl ?? globalThis.fetch).bind(globalThis);
    this.#timeoutMs = timeoutMs;
    this.tenant = tenant;
  }

  async #request(method, path, { query, json, bytes, contentType, raw, noTenant } = {}) {
    const params = new URLSearchParams();
    for (const [key, value] of query ?? []) if (value !== undefined && value !== null) params.append(key, value);
    if (!noTenant && this.tenant !== undefined && this.tenant !== null) params.append("tenant", this.tenant);
    const url = `${this.#baseUrl}/api/keep/v1${path}${params.size ? `?${params}` : ""}`;
    const init = { method, headers: { ...this.#headers }, redirect: "error" };
    if (json !== undefined) {
      init.body = JSON.stringify(json);
      init.headers["Content-Type"] = "application/json";
    } else if (bytes !== undefined) {
      init.body = bytes;
      init.headers["Content-Type"] = contentType ?? "application/octet-stream";
    }
    if (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function") init.signal = AbortSignal.timeout(this.#timeoutMs);
    const { res, value } = await fetchOrThrow(this.#fetch, url, init, async (r) =>
      r.status >= 200 && r.status < 300 && raw ? new Uint8Array(await r.arrayBuffer()) : r.text());
    if (res.status >= 200 && res.status < 300) {
      if (raw) return value;
      try { return value ? JSON.parse(value) : {}; } catch { throw new BastionaryError(res.status, "bad_response", "response was not JSON"); }
    }
    const text = value;
    let body = {};
    try { body = text ? JSON.parse(text) : {}; } catch { /* use the generic HTTP error */ }
    if (body && typeof body.error === "string") throw new BastionaryError(res.status, body.error, body.message ?? "request failed");
    if (body && Array.isArray(body.detail)) throw new BastionaryError(res.status, "validation_error", "request failed", body.detail);
    if (body && typeof body.detail === "string") throw new BastionaryError(res.status, `http_${res.status}`, body.detail);
    throw new BastionaryError(res.status, `http_${res.status}`, "request failed");
  }

  /** Store an object. */
  async putObject(bucket, key, data, { contentType } = {}) { if (!(data instanceof Uint8Array)) throw new TypeError("data must be a Uint8Array"); return this.#request("PUT", `/storage/${segment(bucket)}/${keyPath(key)}`, { bytes: data, contentType }); }
  /** Retrieve an object. */
  async getObject(bucket, key) { return this.#request("GET", `/storage/${segment(bucket)}/${keyPath(key)}`, { raw: true }); }
  /** Delete an object. */
  async deleteObject(bucket, key) { await this.#request("DELETE", `/storage/${segment(bucket)}/${keyPath(key)}`); }
  /** List objects in a bucket. */
  async listKeys(bucket, { prefix, limit, cursor } = {}) { return this.#request("GET", `/storage/${segment(bucket)}`, { query: [["prefix", prefix], ["limit", limit], ["cursor", cursor]] }); }
  /** Return storage usage. */
  async usage() { return this.#request("GET", "/storage"); }
  /** Push sync deltas. */
  async push(app, clientId, deltas) { return this.#request("POST", `/sync/${segment(app)}/delta`, { json: { client_id: clientId, deltas } }); }
  /** Pull sync deltas. */
  async pull(app, { cursor, limit } = {}) { return this.#request("GET", `/sync/${segment(app)}/since`, { query: [["cursor", cursor], ["limit", limit]] }); }
  /** Read sync state. */
  async state(app, { entityId, after, limit } = {}) { return this.#request("GET", `/sync/${segment(app)}/state`, { query: [["entity_id", entityId], ["after", after], ["limit", limit]] }); }
  /** Index a search document. */
  async index(app, docId, doc) { return this.#request("PUT", `/search/${segment(app)}/${segment(docId)}`, { json: doc }); }
  /** Remove a search document. */
  async unindex(app, docId) { await this.#request("DELETE", `/search/${segment(app)}/${segment(docId)}`); }
  /** Search indexed documents. */
  async search(app, q, { limit } = {}) { return this.#request("GET", `/search/${segment(app)}`, { query: [["q", q], ["limit", limit]] }); }
  /** Return realtime presence. */
  async presence() { return this.#request("GET", "/realtime/presence"); }
  /** Share an owner resource with a user. */
  async share(kind, name, userId, relation) { return this.#request("POST", "/shares", { json: { kind, name, user_id: userId, relation }, noTenant: true }); }
  /** Remove an owner resource share from a user. */
  async unshare(kind, name, userId, relation) { return this.#request("DELETE", "/shares", { query: [["kind", kind], ["name", name], ["user_id", userId], ["relation", relation]], noTenant: true }); }
  /** List owner resource shares. */
  async shares({ cursor, limit } = {}) { return this.#request("GET", "/shares", { query: [["cursor", cursor], ["limit", limit]], noTenant: true }); }
}
