import { createHash, createPrivateKey, createPublicKey, createSign, createVerify, timingSafeEqual } from "node:crypto";
import { readFileSync } from "node:fs";
import { domainToASCII } from "node:url";

const CRLF = "\r\n";
const DEFAULT_SIGNED_HEADERS = Object.freeze([
  "from",
  "sender",
  "reply-to",
  "to",
  "cc",
  "subject",
  "date",
  "message-id",
  "mime-version",
  "content-type",
  "content-transfer-encoding",
]);

function networkNormal(value) {
  return String(value ?? "").replace(/\r\n/g, "\n").replace(/\r/g, "\n").replace(/\n/g, CRLF);
}

function normalizeDomain(value) {
  const ascii = domainToASCII(String(value ?? "").trim().replace(/\.$/, "")).toLowerCase();
  if (!ascii || ascii.length > 253 || !ascii.split(".").every((label) => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label))) {
    throw new Error("invalid DKIM domain");
  }
  return ascii;
}

function normalizeSelector(value) {
  const selector = String(value ?? "").trim();
  if (!selector || selector.length > 253 || !selector.split(".").every((label) => /^[A-Za-z0-9](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9])?$/.test(label))) {
    throw new Error("invalid DKIM selector");
  }
  return selector;
}

function splitMessage(raw) {
  const normalized = networkNormal(raw);
  const separator = normalized.indexOf(`${CRLF}${CRLF}`);
  if (separator < 0) throw new Error("message has no header/body separator");
  return {
    normalized,
    headerBlock: normalized.slice(0, separator),
    body: normalized.slice(separator + 4),
  };
}

function parseHeaders(headerBlock) {
  const headers = [];
  for (const line of headerBlock === "" ? [] : headerBlock.split(CRLF)) {
    if (/^[ \t]/.test(line)) {
      if (!headers.length) throw new Error("orphan header continuation");
      headers[headers.length - 1].raw += `${CRLF}${line}`;
      continue;
    }
    const colon = line.indexOf(":");
    if (colon <= 0 || !/^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$/.test(line.slice(0, colon))) {
      throw new Error("malformed message header");
    }
    const name = line.slice(0, colon);
    headers.push({ name, lowerName: name.toLowerCase(), raw: line });
  }
  return headers;
}

function canonicalizeBody(body, mode = "simple") {
  const normalized = networkNormal(body);
  const reduced = mode === "relaxed"
    ? normalized
      .split(CRLF)
      .map((line) => line.replace(/[ \t]+$/g, "").replace(/[ \t]+/g, " "))
      .join(CRLF)
    : normalized;
  return Buffer.from(`${reduced.replace(/(?:\r\n)*$/, "")}${CRLF}`, "utf8");
}

function canonicalizeHeader(raw, mode = "simple") {
  if (mode === "simple") return `${raw}${CRLF}`;
  const colon = raw.indexOf(":");
  if (colon <= 0) throw new Error("malformed header during DKIM canonicalization");
  const name = raw.slice(0, colon).toLowerCase();
  const value = raw
    .slice(colon + 1)
    .replace(/\r\n[ \t]+/g, " ")
    .replace(/[ \t]+/g, " ")
    .replace(/^[ \t]+|[ \t]+$/g, "");
  return `${name}:${value}${CRLF}`;
}

function rawHeaderValue(raw) {
  return raw.slice(raw.indexOf(":") + 1);
}

function parseTagList(value) {
  const tags = new Map();
  const order = [];
  const unfolded = String(value ?? "").replace(/\r\n[ \t]+/g, " ");
  for (const segment of unfolded.split(";")) {
    const part = segment.trim();
    if (!part) continue;
    const equals = part.indexOf("=");
    if (equals <= 0) throw new Error("malformed DKIM tag list");
    const name = part.slice(0, equals).trim().toLowerCase();
    if (!/^[a-z][a-z0-9_]*$/.test(name) || tags.has(name)) throw new Error("invalid or duplicate DKIM tag");
    tags.set(name, part.slice(equals + 1).trim());
    order.push(name);
  }
  Object.defineProperty(tags, "order", { value: order });
  return tags;
}

function stripSignatureValue(raw) {
  const colon = raw.indexOf(":");
  const value = raw.slice(colon + 1);
  let found = false;
  const stripped = value.replace(/(^|;)([ \t\r\n]*b[ \t]*=)[^;]*/i, (_all, delimiter, tag) => {
    found = true;
    return `${delimiter}${tag}`;
  });
  if (!found) throw new Error("DKIM signature has no b tag");
  return `${raw.slice(0, colon + 1)}${stripped}`;
}

function selectedHeaderData(headers, names, mode) {
  const used = new Set();
  let data = "";
  for (const requested of names) {
    const name = requested.toLowerCase();
    let selected = -1;
    for (let index = headers.length - 1; index >= 0; index--) {
      if (!used.has(index) && headers[index].lowerName === name) {
        selected = index;
        break;
      }
    }
    if (selected >= 0) {
      used.add(selected);
      data += canonicalizeHeader(headers[selected].raw, mode);
    }
  }
  return data;
}

function formatSignatureHeader(tags, signature) {
  const lines = tags.map(([name, value], index) => `${index === 0 ? "DKIM-Signature: " : "\t"}${name}=${value};`);
  const chunks = String(signature ?? "").match(/.{1,64}/g) ?? [];
  lines.push(`\tb=${chunks.shift() ?? ""}`);
  for (const chunk of chunks) lines.push(`\t${chunk}`);
  return lines.join(CRLF);
}

function constantEqual(left, right) {
  const a = Buffer.from(String(left ?? ""), "ascii");
  const b = Buffer.from(String(right ?? ""), "ascii");
  return a.length === b.length && timingSafeEqual(a, b);
}

function txtRecords(answer) {
  if (!Array.isArray(answer)) return [];
  return answer.map((record) => Array.isArray(record) ? record.join("") : String(record));
}

function isNotFound(error) {
  return ["ENODATA", "ENOTFOUND", "ENOENT", "ENXDOMAIN"].includes(error?.code);
}

function isTemporary(error) {
  return ["EAI_AGAIN", "ESERVFAIL", "ETIMEOUT", "ECONNREFUSED", "ECONNRESET"].includes(error?.code);
}

function verificationResult(result, signature, reason) {
  return {
    result,
    domain: signature?.domain ?? null,
    selector: signature?.selector ?? null,
    reason,
  };
}

export function createDkimSigner({ domain, selector, privateKey, now = () => Date.now(), signedHeaders = DEFAULT_SIGNED_HEADERS } = {}) {
  const signingDomain = normalizeDomain(domain);
  const signingSelector = normalizeSelector(selector);
  const key = privateKey?.type === "private" ? privateKey : createPrivateKey(privateKey);
  if (key.asymmetricKeyType !== "rsa") throw new Error("DKIM private key must be RSA");
  const headersToSign = [...new Set([...signedHeaders].map((name) => String(name).toLowerCase()))];
  if (headersToSign.some((name) => !/^[!#$%&'*+\-.^_`|~0-9a-z]+$/.test(name))) throw new Error("invalid DKIM signed header name");
  if (!headersToSign.includes("from")) throw new Error("DKIM signed header list must include From");

  return {
    domain: signingDomain,
    selector: signingSelector,
    sign(raw) {
      const message = splitMessage(raw);
      const headers = parseHeaders(message.headerBlock);
      if (!headers.some((header) => header.lowerName === "from")) throw new Error("cannot DKIM-sign a message without From");
      // Sign every existing instance from bottom to top, plus one absent
      // instance. The extra h= occurrence makes later header injection break
      // the signature instead of leaving an attacker-added From/Subject intact.
      const messageHeaderNames = headersToSign.flatMap((name) => {
        const count = headers.filter((header) => header.lowerName === name).length;
        return Array(Math.max(1, count + 1)).fill(name);
      });

      const bodyHash = createHash("sha256").update(canonicalizeBody(message.body, "simple")).digest("base64");
      const tagPairs = [
        ["v", "1"],
        ["a", "rsa-sha256"],
        ["c", "relaxed/simple"],
        ["d", signingDomain],
        ["s", signingSelector],
        ["t", String(Math.floor(now() / 1000))],
        ["h", messageHeaderNames.join(":")],
        ["bh", bodyHash],
      ];
      const unsignedHeader = formatSignatureHeader(tagPairs, "");
      const signingData = selectedHeaderData(headers, messageHeaderNames, "relaxed")
        + canonicalizeHeader(unsignedHeader, "relaxed").slice(0, -2);
      const signature = createSign("RSA-SHA256").update(Buffer.from(signingData, "utf8")).sign(key, "base64");
      const signatureHeader = formatSignatureHeader(tagPairs, signature);
      return `${signatureHeader}${CRLF}${message.normalized}`;
    },
  };
}

export function createDkimSignerFromEnv({ env = process.env, readFile = readFileSync, logger = console, now } = {}) {
  const domain = env.MAILSERVER_DKIM_DOMAIN;
  const selector = env.MAILSERVER_DKIM_SELECTOR;
  const keyPath = env.MAILSERVER_DKIM_PRIVATE_KEY;
  if (!domain && !selector && !keyPath) {
    logger?.warn?.("[mail-server] DKIM is unconfigured; outbound messages will be unsigned");
    return null;
  }
  if (!domain || !selector || !keyPath) throw new Error("DKIM configuration requires domain, selector, and private-key path");
  return createDkimSigner({ domain, selector, privateKey: readFile(keyPath), now });
}

async function verifyOne(message, headers, signatureHeader, resolver, now) {
  let tags;
  let signature;
  try {
    tags = parseTagList(rawHeaderValue(signatureHeader.raw));
    const required = ["v", "a", "b", "bh", "d", "h", "s"];
    if (required.some((tag) => !tags.has(tag))) throw new Error("missing required signature tag");
    if (tags.order[0] !== "v" || tags.get("v") !== "1") throw new Error("unsupported signature version");
    const algorithm = tags.get("a").toLowerCase();
    // RFC 8301: rsa-sha1 signatures must not be treated as valid.
    if (algorithm !== "rsa-sha256" && algorithm !== "rsa-sha1") throw new Error("unsupported signature algorithm");
    const [headerMode, bodyMode = "simple"] = (tags.get("c") ?? "simple/simple").toLowerCase().split("/");
    if (!["simple", "relaxed"].includes(headerMode) || !["simple", "relaxed"].includes(bodyMode)) {
      throw new Error("unsupported canonicalization");
    }
    const signedNames = tags.get("h").split(":").map((name) => name.trim().toLowerCase()).filter(Boolean);
    if (!signedNames.length || signedNames.some((name) => !/^[!#$%&'*+\-.^_`|~0-9a-z]+$/.test(name))) {
      throw new Error("invalid signed header list");
    }
    if (!signedNames.includes("from")) throw new Error("From is not signed");
    const domain = normalizeDomain(tags.get("d"));
    const selector = normalizeSelector(tags.get("s"));
    signature = { domain, selector };
    if (algorithm === "rsa-sha1") return verificationResult("policy", signature, "rsa-sha1 signatures are not accepted (RFC 8301)");
    const identity = tags.get("i");
    if (identity) {
      const identityDomain = normalizeDomain(identity.slice(identity.lastIndexOf("@") + 1));
      if (identityDomain !== domain && !identityDomain.endsWith(`.${domain}`)) throw new Error("signature identity is outside signing domain");
    }
    const timestamp = tags.has("t") ? Number(tags.get("t")) : null;
    const expires = tags.has("x") ? Number(tags.get("x")) : null;
    if ((timestamp !== null && !Number.isSafeInteger(timestamp)) || (expires !== null && !Number.isSafeInteger(expires))) {
      throw new Error("invalid signature timestamp");
    }
    if (expires !== null && ((timestamp !== null && expires < timestamp) || Math.floor(now() / 1000) > expires)) {
      throw new Error("signature expired");
    }

    const hashName = algorithm === "rsa-sha1" ? "sha1" : "sha256";
    let bodyBytes = canonicalizeBody(message.body, bodyMode);
    if (tags.has("l")) {
      const length = Number(tags.get("l"));
      if (!Number.isSafeInteger(length) || length < 0 || length > bodyBytes.length) throw new Error("invalid body length tag");
      // Anything past l= is unsigned: a forwarder or attacker could append to
      // it. Refuse such a signature instead of vouching for the added text.
      if (length < bodyBytes.length) return verificationResult("policy", signature, "body length tag leaves content unsigned");
    }
    const computedBodyHash = createHash(hashName).update(bodyBytes).digest("base64");
    if (!constantEqual(computedBodyHash, tags.get("bh").replace(/[ \t]/g, ""))) {
      return verificationResult("fail", signature, "body hash mismatch");
    }

    const queryMethods = (tags.get("q") ?? "dns/txt").toLowerCase().split(":");
    if (!queryMethods.includes("dns/txt")) throw new Error("no supported key query method");
    let answers;
    try {
      answers = txtRecords(await resolver.resolveTxt(`${selector}._domainkey.${domain}`));
    } catch (error) {
      if (isNotFound(error)) return verificationResult("fail", signature, "public key not found");
      if (isTemporary(error)) return verificationResult("temperror", signature, "temporary public-key lookup failure");
      return verificationResult("permerror", signature, "public-key lookup failure");
    }
    if (answers.length !== 1) return verificationResult("permerror", signature, "public key record is missing or ambiguous");
    const keyTags = parseTagList(answers[0]);
    if (keyTags.has("v") && (keyTags.order[0] !== "v" || keyTags.get("v").toUpperCase() !== "DKIM1")) throw new Error("invalid key version");
    if ((keyTags.get("k") ?? "rsa").toLowerCase() !== "rsa") throw new Error("key type does not match signature");
    if (keyTags.has("h") && !keyTags.get("h").toLowerCase().split(":").includes(hashName)) throw new Error("hash is not allowed by key");
    if (keyTags.has("s")) {
      const services = keyTags.get("s").toLowerCase().split(":");
      if (!services.includes("*") && !services.includes("email")) throw new Error("key is not valid for email");
    }
    if ((keyTags.get("t") ?? "").toLowerCase().split(":").includes("s") && identity) {
      const identityDomain = normalizeDomain(identity.slice(identity.lastIndexOf("@") + 1));
      if (identityDomain !== domain) throw new Error("strict key identity mismatch");
    }
    const encodedPublicKey = (keyTags.get("p") ?? "").replace(/[ \t]/g, "");
    if (encodedPublicKey && !/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(encodedPublicKey)) {
      throw new Error("malformed DKIM public key");
    }
    const publicBytes = Buffer.from(encodedPublicKey, "base64");
    if (!publicBytes.length) throw new Error("DKIM key is revoked or empty");
    const publicKey = createPublicKey({ key: publicBytes, format: "der", type: "spki" });
    if (publicKey.asymmetricKeyType !== "rsa") throw new Error("DKIM key is not RSA");
    if ((publicKey.asymmetricKeyDetails?.modulusLength ?? 0) < 1024) throw new Error("DKIM RSA key is too small");

    const signingData = selectedHeaderData(headers, signedNames, headerMode)
      + canonicalizeHeader(stripSignatureValue(signatureHeader.raw), headerMode).slice(0, -2);
    const encodedSignature = tags.get("b").replace(/[ \t]/g, "");
    if (!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(encodedSignature)) {
      throw new Error("malformed signature data");
    }
    const ok = createVerify(algorithm === "rsa-sha1" ? "RSA-SHA1" : "RSA-SHA256")
      .update(Buffer.from(signingData, "utf8"))
      .verify(publicKey, Buffer.from(encodedSignature, "base64"));
    return verificationResult(ok ? "pass" : "fail", signature, ok ? null : "signature mismatch");
  } catch (error) {
    return verificationResult("permerror", signature, error instanceof Error ? error.message : "invalid signature");
  }
}

export async function verifyDkim({ raw, resolver, now = () => Date.now(), maxSignatures = 20 } = {}) {
  if (!resolver?.resolveTxt) throw new Error("DKIM verification requires a DNS resolver");
  let message;
  let headers;
  try {
    message = splitMessage(raw);
    headers = parseHeaders(message.headerBlock);
  } catch (error) {
    return { result: "permerror", signatures: [], reason: error instanceof Error ? error.message : "malformed message" };
  }
  const signatureHeaders = headers.filter((header) => header.lowerName === "dkim-signature");
  if (!signatureHeaders.length) return { result: "none", signatures: [], reason: null };
  if (signatureHeaders.length > maxSignatures) return { result: "permerror", signatures: [], reason: "too many DKIM signatures" };

  const signatures = await Promise.all(signatureHeaders.map((header) => verifyOne(message, headers, header, resolver, now)));
  const result = signatures.some((entry) => entry.result === "pass")
    ? "pass"
    : signatures.some((entry) => entry.result === "temperror")
      ? "temperror"
      : signatures.some((entry) => entry.result === "permerror")
        ? "permerror"
        : signatures.every((entry) => entry.result === "policy")
          ? "policy"
          : "fail";
  return { result, signatures, reason: signatures.find((entry) => entry.result === result)?.reason ?? null };
}

export const dkimInternals = Object.freeze({ canonicalizeBody, canonicalizeHeader, parseHeaders, splitMessage });
