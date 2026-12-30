const MAX_LISTED_RECIPIENTS = 20;

function headerValue(name, value) {
  const text = String(value);
  if (/[\r\n]/.test(text)) {
    throw new RangeError(`header ${name} must not contain CR or LF`);
  }
  return text;
}

function bodyLine(value) {
  return String(value).replace(/\r\n|\r|\n/g, " ");
}

export function buildBounce({ from, to, originalMessageId, failedRecipients, reason, date }) {
  if (!Array.isArray(failedRecipients) || failedRecipients.length === 0) {
    throw new TypeError("failedRecipients must be a non-empty array");
  }
  const headers = [
    `From: ${headerValue("From", from)}`,
    `To: ${headerValue("To", to)}`,
    "Subject: Mail delivery failed",
    `Date: ${headerValue("Date", date)}`,
    "Auto-Submitted: auto-replied",
    "Content-Type: text/plain; charset=utf-8",
  ];
  const listed = failedRecipients.slice(0, MAX_LISTED_RECIPIENTS).map(bodyLine);
  const body = ["Delivery failed for the following recipients:", ...listed];
  const extra = failedRecipients.length - listed.length;
  if (extra > 0) body.push(`and ${extra} more`);
  body.push(`Reason: ${bodyLine(reason)}`);
  body.push(`Original message id: ${bodyLine(originalMessageId)}`);
  return [...headers, "", ...body].join("\r\n") + "\r\n";
}
