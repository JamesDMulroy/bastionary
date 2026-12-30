import { domainToASCII } from "node:url";
import { getDomain } from "tldts";

function normalizeDomain(value) {
  const ascii = domainToASCII(String(value ?? "").trim().replace(/\.$/, "")).toLowerCase();
  if (!ascii || ascii.length > 253 || !ascii.split(".").every((label) => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label))) {
    throw new Error("invalid DMARC domain");
  }
  return ascii;
}

function organizationalDomain(domain) {
  const normalized = normalizeDomain(domain);
  return getDomain(normalized, { allowPrivateDomains: true })?.toLowerCase() ?? null;
}

function isAligned(authenticatedDomain, fromDomain, mode) {
  let authenticated;
  let author;
  try {
    authenticated = normalizeDomain(authenticatedDomain);
    author = normalizeDomain(fromDomain);
  } catch {
    return false;
  }
  if (mode === "s") return authenticated === author;
  const authenticatedOrg = organizationalDomain(authenticated);
  const authorOrg = organizationalDomain(author);
  return !!authenticatedOrg && authenticatedOrg === authorOrg;
}

function txtRecords(answer) {
  if (!Array.isArray(answer)) return [];
  return answer.map((record) => Array.isArray(record) ? record.join("") : String(record));
}

function isNotFound(error) {
  return ["ENODATA", "ENOTFOUND", "ENOENT", "ENXDOMAIN"].includes(error?.code);
}

function isTemporary(error) {
  return ["EAI_AGAIN", "ESERVFAIL", "ETIMEOUT", "ECONNREFUSED", "ECONNRESET", "EREFUSED"].includes(error?.code);
}

async function lookupPolicyRecords(resolver, domain) {
  try {
    return txtRecords(await resolver.resolveTxt(`_dmarc.${domain}`))
      .filter((record) => /^\s*v\s*=\s*DMARC1\s*(?:;|$)/i.test(record));
  } catch (error) {
    if (isNotFound(error)) return [];
    if (isTemporary(error)) throw Object.assign(new Error("temporary DMARC DNS failure"), { dmarcResult: "temperror" });
    throw Object.assign(new Error("permanent DMARC DNS failure"), { dmarcResult: "permerror" });
  }
}

export function parseDmarcRecord(record) {
  const tags = new Map();
  const ordered = [];
  for (const segment of String(record ?? "").split(";")) {
    const part = segment.trim();
    if (!part) continue;
    const equals = part.indexOf("=");
    if (equals <= 0) throw new Error("malformed DMARC tag");
    const name = part.slice(0, equals).trim().toLowerCase();
    const value = part.slice(equals + 1).trim();
    if (!/^[a-z][a-z0-9_]*$/.test(name) || tags.has(name)) throw new Error("invalid or duplicate DMARC tag");
    tags.set(name, value);
    ordered.push(name);
  }
  if (ordered[0] !== "v" || tags.get("v")?.toUpperCase() !== "DMARC1") throw new Error("invalid DMARC version");
  const policy = tags.get("p")?.toLowerCase();
  if (!new Set(["none", "quarantine", "reject"]).has(policy)) throw new Error("invalid DMARC policy");
  const subdomainPolicy = tags.get("sp")?.toLowerCase();
  if (subdomainPolicy && !new Set(["none", "quarantine", "reject"]).has(subdomainPolicy)) throw new Error("invalid DMARC subdomain policy");
  const adkim = (tags.get("adkim") ?? "r").toLowerCase();
  const aspf = (tags.get("aspf") ?? "r").toLowerCase();
  if (!["r", "s"].includes(adkim) || !["r", "s"].includes(aspf)) throw new Error("invalid DMARC alignment mode");
  const pct = tags.has("pct") ? Number(tags.get("pct")) : 100;
  if (!Number.isInteger(pct) || pct < 0 || pct > 100) throw new Error("invalid DMARC percentage");
  return { policy, subdomainPolicy: subdomainPolicy ?? null, adkim, aspf, pct };
}

function emptyResult(result, reason = null) {
  return {
    result,
    policy: "none",
    disposition: "none",
    policyDomain: null,
    fromDomain: null,
    spfAligned: false,
    dkimAligned: false,
    pct: 100,
    reason,
  };
}

export async function evaluateDmarc({ fromDomain, spf, dkim, resolver } = {}) {
  if (!resolver?.resolveTxt) throw new Error("DMARC evaluation requires a DNS resolver");
  let authorDomain;
  try {
    authorDomain = normalizeDomain(fromDomain);
  } catch (error) {
    return { ...emptyResult("permerror", error.message), fromDomain: null };
  }

  try {
    let policyDomain = authorDomain;
    let inherited = false;
    let records = await lookupPolicyRecords(resolver, authorDomain);
    if (!records.length) {
      const organization = organizationalDomain(authorDomain);
      if (organization && organization !== authorDomain) {
        policyDomain = organization;
        inherited = true;
        records = await lookupPolicyRecords(resolver, organization);
      }
    }
    if (!records.length) return { ...emptyResult("none"), fromDomain: authorDomain };
    if (records.length > 1) return { ...emptyResult("permerror", "multiple DMARC policy records"), fromDomain: authorDomain };

    let parsed;
    try {
      parsed = parseDmarcRecord(records[0]);
    } catch (error) {
      return { ...emptyResult("permerror", error.message), policyDomain, fromDomain: authorDomain };
    }
    const policy = inherited && parsed.subdomainPolicy ? parsed.subdomainPolicy : parsed.policy;
    const spfAligned = spf?.result === "pass" && isAligned(spf.domain, authorDomain, parsed.aspf);
    const dkimAligned = (dkim?.signatures ?? []).some(
      (signature) => signature?.result === "pass" && isAligned(signature.domain, authorDomain, parsed.adkim),
    );
    if (spfAligned || dkimAligned) {
      return {
        result: "pass",
        policy,
        disposition: "none",
        policyDomain,
        fromDomain: authorDomain,
        spfAligned,
        dkimAligned,
        pct: parsed.pct,
        reason: null,
      };
    }
    if (spf?.result === "temperror" || dkim?.result === "temperror") {
      return {
        result: "temperror",
        policy,
        disposition: "none",
        policyDomain,
        fromDomain: authorDomain,
        spfAligned: false,
        dkimAligned: false,
        pct: parsed.pct,
        reason: "underlying authentication had a temporary error",
      };
    }
    return {
      result: "fail",
      policy,
      disposition: policy,
      policyDomain,
      fromDomain: authorDomain,
      spfAligned: false,
      dkimAligned: false,
      pct: parsed.pct,
      reason: null,
    };
  } catch (error) {
    return {
      ...emptyResult(error?.dmarcResult ?? "permerror", error instanceof Error ? error.message : "DMARC evaluation failed"),
      fromDomain: authorDomain,
    };
  }
}

export const dmarcInternals = Object.freeze({ isAligned, organizationalDomain });
