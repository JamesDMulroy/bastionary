const DOMAIN_CHARS = /^[A-Za-z0-9.-]+$/;
const MESSAGE_ID = /^<([A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]{1,64})@([^\s<>@]+)>$/;
const RANDOM_LENGTH = 12;

export function makeMessageId(domain, now = Date.now(), rand = () => Math.random()) {
  if (typeof domain !== "string" || domain.length === 0) {
    throw new TypeError("domain must be a non-empty string");
  }
  if (!DOMAIN_CHARS.test(domain)) {
    throw new RangeError("domain may contain only letters, digits, dot and hyphen");
  }
  let random = "";
  for (let i = 0; i < RANDOM_LENGTH; i += 1) {
    random += Math.floor(rand() * 36).toString(36);
  }
  return "<" + now.toString(36) + "." + random + "@" + domain + ">";
}

export function isValidMessageId(text) {
  return typeof text === "string" && MESSAGE_ID.test(text);
}

export function domainOfMessageId(text) {
  if (typeof text !== "string") return null;
  const match = MESSAGE_ID.exec(text);
  return match ? match[2].toLowerCase() : null;
}
