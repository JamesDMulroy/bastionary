function parseIPv4(text) {
  const parts = text.split(".");
  if (parts.length !== 4) return null;
  let value = 0n;
  for (const part of parts) {
    if (!/^\d{1,3}$/.test(part)) return null;
    const octet = Number(part);
    if (octet > 255) return null;
    value = (value << 8n) | BigInt(octet);
  }
  return value;
}

function parseGroups(text) {
  if (text === "") return [];
  const groups = text.split(":");
  const out = [];
  for (const group of groups) {
    if (!/^[0-9a-fA-F]{1,4}$/.test(group)) return null;
    out.push(parseInt(group, 16));
  }
  return out;
}

function parseIPv6(text) {
  if (!text.includes(":")) return null;
  let work = text;
  let tail = [];
  const lastColon = work.lastIndexOf(":");
  const last = work.slice(lastColon + 1);
  if (last.includes(".")) {
    const v4 = parseIPv4(last);
    if (v4 === null) return null;
    tail = [Number(v4 >> 16n), Number(v4 & 0xffffn)];
    work = work.slice(0, lastColon + 1);
    if (!work.endsWith("::")) work = work.slice(0, -1);
  }

  const halves = work.split("::");
  if (halves.length > 2) return null;

  let groups;
  if (halves.length === 2) {
    const head = parseGroups(halves[0]);
    const rest = parseGroups(halves[1]);
    if (head === null || rest === null) return null;
    const fill = 8 - head.length - rest.length - tail.length;
    if (fill < 1) return null;
    groups = [...head, ...new Array(fill).fill(0), ...rest, ...tail];
  } else {
    const all = parseGroups(halves[0]);
    if (all === null) return null;
    groups = [...all, ...tail];
  }
  if (groups.length !== 8) return null;

  let value = 0n;
  for (const group of groups) value = (value << 16n) | BigInt(group);
  return value;
}

function parseAddress(text) {
  if (typeof text !== "string") return null;
  const trimmed = text.trim();
  if (trimmed === "") return null;
  if (trimmed.includes(":")) {
    const bits = parseIPv6(trimmed);
    if (bits === null) return null;
    if (bits >> 32n === 0xffffn) {
      return { family: 4, bits: bits & 0xffffffffn, mapped: true };
    }
    return { family: 6, bits, mapped: false };
  }
  const bits = parseIPv4(trimmed);
  if (bits === null) return null;
  return { family: 4, bits, mapped: false };
}

export function parseCidr(text) {
  if (typeof text !== "string") return null;
  const trimmed = text.trim();
  const slash = trimmed.indexOf("/");
  const addrText = slash === -1 ? trimmed : trimmed.slice(0, slash);
  const addr = parseAddress(addrText);
  if (addr === null) return null;

  const width = addr.mapped ? 128 : addr.family === 4 ? 32 : 128;
  let prefix = width;
  if (slash !== -1) {
    const prefixText = trimmed.slice(slash + 1);
    if (!/^\d{1,3}$/.test(prefixText)) return null;
    prefix = Number(prefixText);
    if (prefix > width) return null;
  }

  if (addr.mapped) {
    if (prefix < 96) return null;
    prefix -= 96;
  }

  const familyWidth = addr.family === 4 ? 32 : 128;
  const hostBits = BigInt(familyWidth - prefix);
  const bits = (addr.bits >> hostBits) << hostBits;
  return { family: addr.family, bits, prefix };
}

export function ipInCidr(ip, cidr) {
  const addr = parseAddress(ip);
  if (addr === null) return false;
  const net = typeof cidr === "string" ? parseCidr(cidr) : cidr;
  if (
    net === null ||
    typeof net !== "object" ||
    net.family !== addr.family ||
    typeof net.bits !== "bigint" ||
    !Number.isInteger(net.prefix)
  ) {
    return false;
  }
  const familyWidth = addr.family === 4 ? 32 : 128;
  if (net.prefix < 0 || net.prefix > familyWidth) return false;
  const hostBits = BigInt(familyWidth - net.prefix);
  return addr.bits >> hostBits === net.bits >> hostBits;
}

export function matchesAny(ip, cidrList) {
  if (!Array.isArray(cidrList)) return false;
  return cidrList.some((cidr) => ipInCidr(ip, cidr));
}
