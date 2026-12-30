import net from "node:net";
import { domainToASCII } from "node:url";

const DNS_TERM_LIMIT = 10;
const VOID_LOOKUP_LIMIT = 2;
const ADDRESS_LIMIT = 10;

class SpfEvaluationError extends Error {
  constructor(result, message) {
    super(message);
    this.name = "SpfEvaluationError";
    this.result = result;
  }
}

const fail = (result, message) => { throw new SpfEvaluationError(result, message); };

function normalizeDomain(value) {
  const ascii = domainToASCII(String(value ?? "").trim().replace(/\.$/, "")).toLowerCase();
  if (!ascii || ascii.length > 253 || !ascii.split(".").every((label) => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label))) {
    fail("permerror", "invalid SPF domain");
  }
  return ascii;
}

function normalizeIp(value) {
  const input = String(value ?? "").trim().replace(/^\[|\]$/g, "").split("%")[0];
  const mapped = input.match(/^::ffff:(\d+\.\d+\.\d+\.\d+)$/i);
  return mapped && net.isIP(mapped[1]) === 4 ? mapped[1] : input;
}

function parseIpv4(value) {
  if (net.isIP(value) !== 4) return null;
  return value.split(".").reduce((number, octet) => (number << 8n) | BigInt(Number(octet)), 0n);
}

function parseIpv6(value) {
  if (net.isIP(value) !== 6) return null;
  let address = value.toLowerCase().split("%")[0];
  if (address.includes(".")) {
    const lastColon = address.lastIndexOf(":");
    const ipv4 = parseIpv4(address.slice(lastColon + 1));
    if (ipv4 === null) return null;
    address = `${address.slice(0, lastColon)}:${Number((ipv4 >> 16n) & 0xffffn).toString(16)}:${Number(ipv4 & 0xffffn).toString(16)}`;
  }
  if ((address.match(/::/g) ?? []).length > 1) return null;
  const compressed = address.includes("::");
  const [leftText, rightText = ""] = address.split("::");
  const left = leftText ? leftText.split(":") : [];
  const right = rightText ? rightText.split(":") : [];
  const missing = 8 - left.length - right.length;
  if ((compressed && missing < 1) || (!compressed && missing !== 0)) return null;
  const parts = [...left, ...Array(missing).fill("0"), ...right];
  if (parts.length !== 8 || parts.some((part) => !/^[0-9a-f]{1,4}$/i.test(part))) return null;
  return parts.reduce((number, part) => (number << 16n) | BigInt(parseInt(part, 16)), 0n);
}

function parseIp(value) {
  const normalized = normalizeIp(value);
  const version = net.isIP(normalized);
  if (version === 4) return { version, value: parseIpv4(normalized), normalized, bits: 32 };
  if (version === 6) return { version, value: parseIpv6(normalized), normalized, bits: 128 };
  return null;
}

function cidrMatch(ip, network, prefix) {
  const target = parseIp(ip);
  const base = parseIp(network);
  if (!target || !base || target.version !== base.version) return false;
  const length = prefix == null ? target.bits : Number(prefix);
  if (!Number.isInteger(length) || length < 0 || length > target.bits) fail("permerror", "invalid SPF CIDR length");
  if (length === 0) return true;
  const shift = BigInt(target.bits - length);
  return (target.value >> shift) === (base.value >> shift);
}

function isNotFound(error) {
  return ["ENODATA", "ENOTFOUND", "ENOENT", "ENXDOMAIN"].includes(error?.code);
}

function isTemporary(error) {
  return ["EAI_AGAIN", "ESERVFAIL", "ETIMEOUT", "ECONNREFUSED", "ECONNRESET", "EREFUSED"].includes(error?.code);
}

async function dnsLookup(state, method, name) {
  const lookup = state.resolver?.[method];
  if (typeof lookup !== "function") fail("permerror", `DNS resolver does not support ${method}`);
  try {
    const answer = await lookup.call(state.resolver, name);
    if (!Array.isArray(answer) || answer.length === 0) {
      state.voidLookups++;
      if (state.voidLookups > VOID_LOOKUP_LIMIT) fail("permerror", "SPF void lookup limit exceeded");
      return [];
    }
    return answer;
  } catch (error) {
    if (error instanceof SpfEvaluationError) throw error;
    if (isNotFound(error)) {
      state.voidLookups++;
      if (state.voidLookups > VOID_LOOKUP_LIMIT) fail("permerror", "SPF void lookup limit exceeded");
      return [];
    }
    if (isTemporary(error)) fail("temperror", "temporary SPF DNS failure");
    fail("permerror", "permanent SPF DNS failure");
  }
}

function countDnsTerm(state) {
  state.dnsTerms++;
  if (state.dnsTerms > DNS_TERM_LIMIT) fail("permerror", "SPF DNS lookup limit exceeded");
}

function txtRecords(answer) {
  return answer.map((record) => Array.isArray(record) ? record.join("") : String(record));
}

async function spfRecord(domain, state) {
  const records = txtRecords(await dnsLookup(state, "resolveTxt", domain))
    .filter((record) => /^v=spf1(?:[ \t]|$)/i.test(record.trim()));
  if (records.length > 1) fail("permerror", "multiple SPF records");
  return records[0] ?? null;
}

function addressDomain(address) {
  const value = String(address ?? "").trim().replace(/^<|>$/g, "");
  const at = value.lastIndexOf("@");
  if (at <= 0 || at === value.length - 1) return null;
  return { local: value.slice(0, at), domain: normalizeDomain(value.slice(at + 1)) };
}

function macroIp(ip) {
  const parsed = parseIp(ip);
  if (!parsed) return "unknown";
  if (parsed.version === 4) return parsed.normalized;
  return parsed.value.toString(16).padStart(32, "0").split("").join(".");
}

function escapeRegexClass(value) {
  return value.replace(/[\\\]\-^]/g, "\\$&");
}

async function validatedPtrNames(state) {
  if (state.validatedPtr) return state.validatedPtr;
  const names = (await dnsLookup(state, "reverse", state.ip)).slice(0, ADDRESS_LIMIT).map((name) => {
    try { return normalizeDomain(name); } catch { return null; }
  }).filter(Boolean);
  const validated = [];
  for (const name of names) {
    const addresses = await resolveAddresses(name, state);
    if (addresses.some((address) => parseIp(address)?.value === parseIp(state.ip)?.value)) validated.push(name);
  }
  state.validatedPtr = validated;
  return validated;
}

async function macroValue(letter, state) {
  switch (letter.toLowerCase()) {
    case "s": return state.sender;
    case "l": return state.local;
    case "o": return state.senderDomain;
    case "d": return state.currentDomain;
    case "i": return macroIp(state.ip);
    case "p": {
      const names = await validatedPtrNames(state);
      return names.find((name) => name === state.currentDomain || name.endsWith(`.${state.currentDomain}`)) ?? names[0] ?? "unknown";
    }
    case "v": return state.ipVersion === 4 ? "in-addr" : "ip6";
    case "h": return state.helo;
    default: fail("permerror", "unsupported SPF macro");
  }
}

async function expandDomainSpec(spec, state) {
  const input = String(spec ?? "");
  let output = "";
  for (let index = 0; index < input.length; index++) {
    if (input[index] !== "%") {
      output += input[index];
      continue;
    }
    const next = input[++index];
    if (next === "%") output += "%";
    else if (next === "_") output += " ";
    else if (next === "-") output += "%20";
    else if (next === "{") {
      const end = input.indexOf("}", index + 1);
      if (end < 0) fail("permerror", "unterminated SPF macro");
      const expression = input.slice(index + 1, end);
      const match = expression.match(/^([slodipvh])([0-9]*)(r?)([.\-+,\/_=]*)$/i);
      if (!match) fail("permerror", "invalid SPF macro");
      const [, letter, digits, reverse, delimiters = "."] = match;
      const value = await macroValue(letter, state);
      const separator = new RegExp(`[${escapeRegexClass(delimiters || ".")}]`);
      let parts = value.split(separator);
      if (reverse) parts = parts.reverse();
      if (digits) {
        const count = Number(digits);
        parts = reverse ? parts.slice(0, count) : parts.slice(-count);
      }
      let expanded = parts.join(".");
      if (letter === letter.toUpperCase()) expanded = encodeURIComponent(expanded).replace(/%[0-9a-f]{2}/gi, (part) => part.toUpperCase());
      output += expanded;
      index = end;
    } else {
      fail("permerror", "invalid SPF percent escape");
    }
  }
  return normalizeDomain(output);
}

async function resolveAddresses(domain, state) {
  const method = state.ipVersion === 4 ? "resolve4" : "resolve6";
  const answer = await dnsLookup(state, method, domain);
  const addresses = answer.map((entry) => typeof entry === "string" ? entry : entry?.address).filter((entry) => parseIp(entry)?.version === state.ipVersion);
  if (addresses.length > ADDRESS_LIMIT) fail("permerror", "SPF address lookup limit exceeded");
  return addresses;
}

function parseDualCidr(mechanism, name) {
  const match = mechanism.match(new RegExp(`^${name}(?::([^/]+))?(?:/(\\d{1,3}))?(?://(\\d{1,3}))?$`, "i"));
  if (!match) fail("permerror", `invalid ${name} mechanism`);
  return { domainSpec: match[1] ?? null, cidr4: match[2] ?? null, cidr6: match[3] ?? null };
}

async function mechanismMatches(mechanism, state) {
  const lower = mechanism.toLowerCase();
  if (lower === "all") return true;

  if (lower.startsWith("ip4:")) {
    const match = mechanism.slice(4).match(/^([^/]+)(?:\/(\d{1,2}))?$/);
    if (!match || net.isIP(match[1]) !== 4) fail("permerror", "invalid ip4 mechanism");
    return state.ipVersion === 4 && cidrMatch(state.ip, match[1], match[2] ?? 32);
  }
  if (lower.startsWith("ip6:")) {
    const match = mechanism.slice(4).match(/^([^/]+)(?:\/(\d{1,3}))?$/);
    if (!match || net.isIP(match[1]) !== 6) fail("permerror", "invalid ip6 mechanism");
    return state.ipVersion === 6 && cidrMatch(state.ip, match[1], match[2] ?? 128);
  }

  if (lower.startsWith("include:")) {
    countDnsTerm(state);
    const target = await expandDomainSpec(mechanism.slice("include:".length), state);
    const included = await checkDomain(target, state);
    if (included.result === "pass") return true;
    if (included.result === "temperror" || included.result === "permerror") fail(included.result, included.reason);
    if (included.result === "none") fail("permerror", "included domain has no SPF record");
    return false;
  }

  if (/^a(?::|\/|$)/i.test(mechanism)) {
    countDnsTerm(state);
    const parsed = parseDualCidr(mechanism, "a");
    const target = parsed.domainSpec ? await expandDomainSpec(parsed.domainSpec, state) : state.currentDomain;
    const prefix = state.ipVersion === 4 ? (parsed.cidr4 ?? 32) : (parsed.cidr6 ?? 128);
    return (await resolveAddresses(target, state)).some((address) => cidrMatch(state.ip, address, prefix));
  }

  if (/^mx(?::|\/|$)/i.test(mechanism)) {
    countDnsTerm(state);
    const parsed = parseDualCidr(mechanism, "mx");
    const target = parsed.domainSpec ? await expandDomainSpec(parsed.domainSpec, state) : state.currentDomain;
    const exchanges = await dnsLookup(state, "resolveMx", target);
    if (exchanges.length > ADDRESS_LIMIT) fail("permerror", "SPF MX lookup limit exceeded");
    const prefix = state.ipVersion === 4 ? (parsed.cidr4 ?? 32) : (parsed.cidr6 ?? 128);
    for (const mx of exchanges) {
      const exchange = normalizeDomain(typeof mx === "string" ? mx : mx.exchange);
      if ((await resolveAddresses(exchange, state)).some((address) => cidrMatch(state.ip, address, prefix))) return true;
    }
    return false;
  }

  if (/^ptr(?::|$)/i.test(mechanism)) {
    countDnsTerm(state);
    const spec = mechanism.includes(":") ? mechanism.slice(mechanism.indexOf(":") + 1) : state.currentDomain;
    const target = typeof spec === "string" && spec === state.currentDomain ? state.currentDomain : await expandDomainSpec(spec, state);
    return (await validatedPtrNames(state)).some((name) => name === target || name.endsWith(`.${target}`));
  }

  if (lower.startsWith("exists:")) {
    countDnsTerm(state);
    const target = await expandDomainSpec(mechanism.slice("exists:".length), state);
    return (await dnsLookup(state, "resolve4", target)).length > 0;
  }

  fail("permerror", "unknown SPF mechanism");
}

function parseRecord(record) {
  const tokens = record.trim().split(/[ \t]+/);
  if (!/^v=spf1$/i.test(tokens.shift() ?? "")) fail("permerror", "invalid SPF version");
  const mechanisms = [];
  const modifiers = new Map();
  for (const token of tokens) {
    const modifier = token.match(/^([A-Za-z][A-Za-z0-9._-]*)=(.*)$/);
    if (modifier) {
      const name = modifier[1].toLowerCase();
      if (modifiers.has(name)) fail("permerror", "duplicate SPF modifier");
      modifiers.set(name, modifier[2]);
      continue;
    }
    const qualifier = /^[+\-~?]/.test(token) ? token[0] : "+";
    const mechanism = qualifier === "+" && token[0] === "+" ? token.slice(1) : /^[\-~?]/.test(token) ? token.slice(1) : token;
    if (!mechanism) fail("permerror", "empty SPF mechanism");
    mechanisms.push({ qualifier, mechanism, token });
  }
  return { mechanisms, modifiers };
}

const QUALIFIER_RESULTS = Object.freeze({ "+": "pass", "-": "fail", "~": "softfail", "?": "neutral" });

async function checkDomain(domain, state) {
  const normalized = normalizeDomain(domain);
  if (state.stack.has(normalized)) fail("permerror", "recursive SPF policy");
  state.stack.add(normalized);
  const previousDomain = state.currentDomain;
  state.currentDomain = normalized;
  try {
    const record = await spfRecord(normalized, state);
    if (!record) return { result: "none", domain: normalized, mechanism: null, reason: null };
    const parsed = parseRecord(record);
    for (const item of parsed.mechanisms) {
      if (await mechanismMatches(item.mechanism, state)) {
        return { result: QUALIFIER_RESULTS[item.qualifier], domain: normalized, mechanism: item.token, reason: null };
      }
    }
    if (parsed.modifiers.has("redirect")) {
      countDnsTerm(state);
      const target = await expandDomainSpec(parsed.modifiers.get("redirect"), state);
      const redirected = await checkDomain(target, state);
      if (redirected.result === "none") fail("permerror", "redirect domain has no SPF record");
      return redirected;
    }
    return { result: "neutral", domain: normalized, mechanism: null, reason: null };
  } finally {
    state.currentDomain = previousDomain;
    state.stack.delete(normalized);
  }
}

export async function evaluateSpf({ ip, mailFrom, helo, resolver } = {}) {
  const parsedIp = parseIp(ip);
  if (!parsedIp) return { result: "permerror", domain: null, mechanism: null, identity: null, reason: "invalid connecting IP" };
  if (!resolver?.resolveTxt) throw new Error("SPF evaluation requires a DNS resolver");
  let identity;
  let sender;
  let senderDomain;
  let local;
  try {
    const hasEnvelopeSender = mailFrom != null && String(mailFrom).trim() !== "";
    const envelope = hasEnvelopeSender ? addressDomain(mailFrom) : null;
    if (hasEnvelopeSender && !envelope) fail("permerror", "invalid MAIL FROM identity");
    if (envelope) {
      identity = "mailfrom";
      senderDomain = envelope.domain;
      local = envelope.local;
      sender = `${local}@${senderDomain}`;
    } else {
      identity = "helo";
      senderDomain = normalizeDomain(helo);
      local = "postmaster";
      sender = `${local}@${senderDomain}`;
    }
    const state = {
      resolver,
      ip: parsedIp.normalized,
      ipVersion: parsedIp.version,
      sender,
      senderDomain,
      local,
      helo: String(helo ?? "").trim().toLowerCase() || senderDomain,
      currentDomain: senderDomain,
      dnsTerms: 0,
      voidLookups: 0,
      validatedPtr: null,
      stack: new Set(),
    };
    const result = await checkDomain(senderDomain, state);
    return { ...result, domain: senderDomain, identity };
  } catch (error) {
    if (error instanceof SpfEvaluationError) {
      return { result: error.result, domain: senderDomain ?? null, mechanism: null, identity: identity ?? null, reason: error.message };
    }
    throw error;
  }
}

export const spfInternals = Object.freeze({ cidrMatch, normalizeIp, parseIp });
