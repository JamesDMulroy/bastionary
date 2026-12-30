import { isIPv6 } from "node:net";

const FOLD = "\r\n\t";

function assertField(name, value, pattern) {
  if (typeof value !== "string" || value.length === 0 || pattern.test(value)) {
    throw new RangeError(`invalid ${name}`);
  }
  return value;
}

const STRICT = /[\r\n<>]/;
const LINE_BREAKS = /[\r\n]/;

export function buildReceived({
  fromHelo,
  fromIp,
  byHost,
  protocol = "ESMTPS",
  id,
  forAddress,
  date,
} = {}) {
  assertField("fromHelo", fromHelo, STRICT);
  assertField("fromIp", fromIp, STRICT);
  assertField("byHost", byHost, STRICT);
  assertField("protocol", protocol, STRICT);
  assertField("id", id, STRICT);
  assertField("date", date, STRICT);
  const hasFor = forAddress !== undefined && forAddress !== null && forAddress !== "";
  if (hasFor) assertField("forAddress", forAddress, LINE_BREAKS);

  const literal = isIPv6(fromIp) ? `[IPv6:${fromIp}]` : `[${fromIp}]`;
  const parts = [
    `Received: from ${fromHelo} (${literal})`,
    `by ${byHost}`,
    `with ${protocol}`,
    hasFor ? `id ${id}` : `id ${id};`,
  ];
  if (hasFor) parts.push(`for <${forAddress}>;`);
  parts.push(date);
  return parts.join(FOLD);
}

export function countReceived(headersText) {
  const text = String(headersText ?? "");
  const lines = text.split(/\r?\n/);
  let count = 0;
  for (const line of lines) {
    if (line === "") break;
    if (/^received:/i.test(line)) count += 1;
  }
  return count;
}

export function isLoop(headersText, max = 25) {
  return countReceived(headersText) > max;
}
