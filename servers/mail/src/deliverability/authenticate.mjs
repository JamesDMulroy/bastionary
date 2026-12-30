import { evaluateDmarc } from "./dmarc.mjs";
import { dkimInternals, verifyDkim } from "./dkim.mjs";
import { evaluateSpf } from "./spf.mjs";

const RESULT_TOKENS = new Set(["pass", "fail", "softfail", "neutral", "none", "temperror", "permerror", "policy"]);

function safeResult(value) {
  const normalized = String(value ?? "none").toLowerCase();
  return RESULT_TOKENS.has(normalized) ? normalized : "permerror";
}

function safeDomain(value) {
  const normalized = String(value ?? "").toLowerCase();
  return /^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?$/.test(normalized) ? normalized : "unknown";
}

function safeToken(value) {
  const normalized = String(value ?? "").toLowerCase();
  return /^[a-z0-9](?:[a-z0-9._-]{0,251}[a-z0-9])?$/.test(normalized) ? normalized : "unknown";
}

export function normalizeAuthservId(value) {
  const normalized = String(value ?? "").trim().toLowerCase().replace(/\.$/, "");
  if (!normalized || normalized.length > 253 || !normalized.split(".").every((label) => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label))) {
    throw new Error("invalid Authentication-Results authserv-id");
  }
  return normalized;
}

function extractFromDomain(raw, parsed) {
  try {
    const message = dkimInternals.splitMessage(raw);
    const fromHeaders = dkimInternals.parseHeaders(message.headerBlock).filter((header) => header.lowerName === "from");
    if (fromHeaders.length !== 1 || parsed?.from?.length !== 1) return null;
    const address = String(parsed.from[0]?.email ?? "");
    const at = address.lastIndexOf("@");
    return at > 0 && at < address.length - 1 ? address.slice(at + 1) : null;
  } catch {
    return null;
  }
}

function formatAuthenticationResults(authservId, spf, dkim, dmarc) {
  const spfProperty = spf.identity === "helo" ? "smtp.helo" : "smtp.mailfrom";
  const selectedSignature = dkim.signatures?.find((signature) => signature.result === "pass") ?? dkim.signatures?.[0];
  const parts = [
    authservId,
    `spf=${safeResult(spf.result)} ${spfProperty}=${safeDomain(spf.domain)}`,
    `dkim=${safeResult(dkim.result)}${selectedSignature ? ` header.d=${safeDomain(selectedSignature.domain)} header.s=${safeToken(selectedSignature.selector)}` : ""}`,
    `dmarc=${safeResult(dmarc.result)} header.from=${safeDomain(dmarc.fromDomain)} policy.dmarc=${dmarc.disposition ?? "none"}`,
  ];
  return parts.join("; ");
}

export function unavailableAuthentication(authservId, reason = "authentication evaluation unavailable") {
  const id = normalizeAuthservId(authservId);
  const spf = { result: "temperror", domain: null, mechanism: null, identity: null, reason };
  const dkim = { result: "temperror", signatures: [], reason };
  const dmarc = {
    result: "temperror",
    policy: "none",
    disposition: "none",
    policyDomain: null,
    fromDomain: null,
    spfAligned: false,
    dkimAligned: false,
    pct: 100,
    reason,
  };
  return { spf, dkim, dmarc, header: formatAuthenticationResults(id, spf, dkim, dmarc) };
}

export async function authenticateInbound({ raw, parsed, ip, mailFrom, helo, resolver, authservId = "bastionary.local", now } = {}) {
  const id = normalizeAuthservId(authservId);
  const fromDomain = extractFromDomain(raw, parsed);
  const [spf, dkim] = await Promise.all([
    evaluateSpf({ ip, mailFrom, helo, resolver }),
    verifyDkim({ raw, resolver, now }),
  ]);
  const dmarc = await evaluateDmarc({ fromDomain, spf, dkim, resolver });
  return { spf, dkim, dmarc, header: formatAuthenticationResults(id, spf, dkim, dmarc) };
}
