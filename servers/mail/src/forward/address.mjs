const MAX_LENGTH = 254;
const CONTROL_CHARS = /[\x00-\x1f\x7f]/;
const ADDRESS_PATTERN = /^[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]+$/;

export function forwardDomain(address) {
  if (typeof address !== "string") {
    return "";
  }
  const at = address.lastIndexOf("@");
  if (at === -1) {
    return "";
  }
  return address.slice(at + 1).toLowerCase();
}

export function normalizeForwardAddress(address) {
  if (typeof address !== "string") {
    return "";
  }
  const trimmed = address.trim();
  const at = trimmed.lastIndexOf("@");
  if (at === -1) {
    return trimmed;
  }
  return trimmed.slice(0, at + 1) + trimmed.slice(at + 1).toLowerCase();
}

export function maskAddress(address) {
  if (typeof address !== "string") {
    return "***";
  }
  const parts = address.split("@");
  if (parts.length !== 2 || parts[0] === "" || parts[1] === "") {
    return "***";
  }
  const [local, domain] = parts;
  const first = Array.from(local)[0];
  return `${local.length === first.length ? "*" : `${first}***`}@${domain}`;
}

export function sameMailbox(a, b) {
  if (typeof a !== "string" || typeof b !== "string") {
    return false;
  }
  const left = a.trim().toLowerCase();
  const right = b.trim().toLowerCase();
  return left !== "" && left === right;
}

export function validateForwardAddress(address, ownEmail) {
  const trimmed = String(address ?? "").trim();
  if (trimmed === "") {
    return { ok: false, reason: "empty" };
  }
  if (CONTROL_CHARS.test(trimmed)) {
    return { ok: false, reason: "bad_syntax" };
  }
  if (trimmed.length > MAX_LENGTH) {
    return { ok: false, reason: "too_long" };
  }
  if (!ADDRESS_PATTERN.test(trimmed)) {
    return { ok: false, reason: "bad_syntax" };
  }
  const local = trimmed.slice(0, trimmed.lastIndexOf("@"));
  if (local.startsWith(".") || local.endsWith(".") || local.includes("..")) {
    return { ok: false, reason: "bad_syntax" };
  }
  const domain = trimmed.slice(trimmed.lastIndexOf("@") + 1);
  if (/^\d+$/.test(domain.slice(domain.lastIndexOf(".") + 1))) {
    return { ok: false, reason: "bad_syntax" };
  }
  const normalized = trimmed.toLowerCase();
  if (normalized === String(ownEmail ?? "").trim().toLowerCase()) {
    return { ok: false, reason: "self" };
  }
  return { ok: true, address: normalized };
}
