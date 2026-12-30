// apps/web/src/lib/mail/vacation.ts
//
// Out-of-office reply: JMAP VacationResponse (RFC 8621 §8). The account has
// exactly one, id "singleton". The mail server sends the reply at delivery
// time, at most once per sender per 7 days, and never to lists or robots.

import type { JMAPInvocation, JMAPResponse } from "@bastionary-mail/core";

export const JMAP_VACATION_CAPABILITY = "urn:ietf:params:jmap:vacationresponse";

export interface VacationResponse {
  isEnabled: boolean;
  /** UTC date `YYYY-MM-DDTHH:MM:SSZ`, or null for "from now". */
  fromDate: string | null;
  /** UTC date, or null for "until switched off". */
  toDate: string | null;
  subject: string | null;
  textBody: string | null;
  htmlBody: string | null;
}

/** The part of JMAPClient this module needs, so tests can pass a fake. */
export interface VacationInvoker {
  invoke(methodCalls: JMAPInvocation[]): Promise<JMAPResponse>;
}

export class VacationError extends Error {
  readonly type: string;
  constructor(type: string, description?: string) {
    super(description ? `${type}: ${description}` : type);
    this.name = "VacationError";
    this.type = type;
  }
}

const ID = "singleton";

function pick(raw: Record<string, unknown> | undefined): VacationResponse {
  const text = (v: unknown) => (typeof v === "string" ? v : null);
  return {
    isEnabled: raw?.isEnabled === true,
    fromDate: text(raw?.fromDate),
    toDate: text(raw?.toDate),
    subject: text(raw?.subject),
    textBody: text(raw?.textBody),
    htmlBody: text(raw?.htmlBody),
  };
}

function responseFor(res: JMAPResponse, callId: string): [string, Record<string, unknown>] {
  const hit = res.methodResponses.find((r) => r[2] === callId);
  if (!hit) throw new VacationError("serverFail", "no response from the mail server");
  const [name, args] = hit;
  if (name === "error") {
    throw new VacationError(String(args.type ?? "serverFail"), args.description as string | undefined);
  }
  return [name, args];
}

function singletonOf(args: Record<string, unknown>): VacationResponse {
  const list = Array.isArray(args.list) ? (args.list as Record<string, unknown>[]) : [];
  return pick(list.find((item) => item.id === ID));
}

export async function getVacation(client: VacationInvoker): Promise<VacationResponse> {
  const res = await client.invoke([["VacationResponse/get", { ids: [ID] }, "v0"]]);
  return singletonOf(responseFor(res, "v0")[1]);
}

/** Saves the changed fields and returns the response as the server now holds it. */
export async function setVacation(
  client: VacationInvoker,
  patch: Partial<VacationResponse>,
): Promise<VacationResponse> {
  const res = await client.invoke([
    ["VacationResponse/set", { update: { [ID]: patch } }, "v0"],
    ["VacationResponse/get", { ids: [ID] }, "v1"],
  ]);
  const [, set] = responseFor(res, "v0");
  const failed = (set.notUpdated as Record<string, { type?: string; description?: string }> | undefined)?.[ID];
  if (failed) throw new VacationError(failed.type ?? "invalidProperties", failed.description);
  return singletonOf(responseFor(res, "v1")[1]);
}

/** A `<input type="datetime-local">` value (local time) as a JMAP UTCDate, or null. */
export function toUtcDate(local: string): string | null {
  if (!local) return null;
  const t = new Date(local).getTime();
  if (!Number.isFinite(t)) return null;
  return new Date(t).toISOString().replace(/\.\d{3}Z$/, "Z");
}

/** A JMAP UTCDate as a `datetime-local` value in the browser's time zone. */
export function toLocalInput(utc: string | null): string {
  if (!utc) return "";
  const d = new Date(utc);
  if (!Number.isFinite(d.getTime())) return "";
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
}

/** A sentence to show the user, or null when the response can be saved. */
export function validateVacation(v: VacationResponse): string | null {
  if (v.isEnabled && !(v.textBody ?? "").trim()) {
    return "Write the message people will get while you are away.";
  }
  if (v.fromDate && v.toDate && Date.parse(v.toDate) <= Date.parse(v.fromDate)) {
    return "The end date must be after the start date.";
  }
  return null;
}
