const LEADING_NOISE = /^\s*(?:(?:re|fwd|fw)\s*:|\[[^\]]*\])/i;

export function normalizeSubject(subject) {
  let s = String(subject ?? "");
  let prev;
  do {
    prev = s;
    s = s.replace(LEADING_NOISE, "");
  } while (s !== prev);
  return s.replace(/\s+/g, " ").trim().toLowerCase();
}

export function computeThreadKey({ messageId, inReplyTo, references, subject } = {}) {
  if (Array.isArray(references) && references.length > 0) {
    return references[0];
  }
  if (inReplyTo) {
    return inReplyTo;
  }
  const normalized = normalizeSubject(subject);
  if (normalized) {
    return `subj:${normalized}`;
  }
  return messageId;
}

export function sameThread(a, b) {
  return a != null && b != null && a === b;
}
