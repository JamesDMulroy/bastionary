export interface BastionaryClientOptions {
  apiKey?: string;
  token?: string;
  fetch?: typeof fetch;
  timeoutMs?: number;
}

export interface CheckOptions { namespace?: string; context?: unknown; contextTuples?: unknown; }
export interface ListObjectsOptions { namespace?: string; limit?: number; }
export interface WriteTupleOptions {
  objectType: string; objectId?: string; relation?: string; subjectType?: string; subjectId?: string;
  subjectRelation?: string; namespace?: string; startsAt?: Date | string; expiresAt?: Date | string;
}
export interface DeleteTupleOptions extends Omit<WriteTupleOptions, "startsAt" | "expiresAt"> {}
export interface ReadTuplesOptions {
  objectType?: string; objectId?: string; relation?: string; subjectType?: string; subjectId?: string;
  namespace?: string; limit?: number; cursor?: string; includeInactive?: boolean;
}
export interface ModelOptions { namespace?: string; notes?: string; }

export class BastionaryError extends Error {
  constructor(status: number, code: string, message: string, errors?: unknown[]);
  name: "BastionaryError";
  status: number;
  code: string;
  errors: unknown[];
  cause?: unknown;
}

export class BastionaryClient {
  constructor(baseUrl: string, options?: BastionaryClientOptions);
  check(subject: string, action: string, resource: string, options?: CheckOptions): Promise<unknown>;
  batchCheck(checks: unknown[]): Promise<unknown>;
  listObjects(subject: string, relation: string, objectType: string, options?: ListObjectsOptions): Promise<unknown[]>;
  writeTuple(options: WriteTupleOptions): Promise<unknown>;
  deleteTuple(options: DeleteTupleOptions): Promise<unknown>;
  readTuples(options?: ReadTuplesOptions): Promise<unknown>;
  getModel(options?: { namespace?: string }): Promise<unknown>;
  putModel(dsl: string, options?: ModelOptions): Promise<unknown>;
  validateModel(dsl: string): Promise<unknown>;
}

export { KeepClient } from "./keep.js";
