// Live updates use a WebSocket to /api/keep/v1/realtime whose first frame is {"action": "auth", "token": ...}.
export interface KeepClientOptions {
  apiKey?: string;
  token?: string;
  tenant?: string;
  fetch?: typeof fetch;
  timeoutMs?: number;
}

export interface KeepShare {
  kind: "bucket" | "app" | "channel" | "all";
  name: string | null;
  user_id: string;
  relation: "read" | "write" | "admin";
}

export declare class KeepClient {
  tenant?: string;
  constructor(baseUrl: string, options?: KeepClientOptions);
  putObject(bucket: string, key: string, data: Uint8Array, options?: { contentType?: string }): Promise<Record<string, unknown>>;
  getObject(bucket: string, key: string): Promise<Uint8Array>;
  deleteObject(bucket: string, key: string): Promise<void>;
  listKeys(bucket: string, options?: { prefix?: string; limit?: number; cursor?: string }): Promise<Record<string, unknown>>;
  usage(): Promise<Record<string, unknown>>;
  push(app: string, clientId: string, deltas: unknown): Promise<Record<string, unknown>>;
  pull(app: string, options?: { cursor?: number | string; limit?: number }): Promise<Record<string, unknown>>;
  state(app: string, options?: { entityId?: string; after?: string; limit?: number }): Promise<Record<string, unknown>>;
  index(app: string, docId: string, doc: Record<string, unknown>): Promise<Record<string, unknown>>;
  unindex(app: string, docId: string): Promise<void>;
  search(app: string, q: string, options?: { limit?: number }): Promise<Record<string, unknown>>;
  presence(): Promise<Record<string, unknown>>;
  share(kind: KeepShare["kind"], name: string | null, userId: string, relation: KeepShare["relation"]): Promise<Record<string, unknown>>;
  unshare(kind: KeepShare["kind"], name: string | null | undefined, userId: string, relation?: KeepShare["relation"]): Promise<Record<string, unknown>>;
  shares(options?: { cursor?: string; limit?: number }): Promise<Record<string, unknown>>;
}
