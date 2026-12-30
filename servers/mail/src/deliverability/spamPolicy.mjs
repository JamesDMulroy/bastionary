export function classifyInbound(auth = {}, policy = { mode: "off" }) {
  const { spf = "none", dkim = "none", dmarc = "none", policy: published } = auth ?? {};
  const mode = policy?.mode ?? "off";
  const reasons = [];

  if (mode === "standard") {
    if (dmarc === "fail" && (published === "quarantine" || published === "reject")) {
      reasons.push("dmarc-fail");
    }
  } else if (mode === "strict") {
    if (dmarc === "fail") reasons.push("dmarc-fail");
    if (spf === "fail") reasons.push("spf-fail");
    if (spf !== "pass" && dkim !== "pass") reasons.push("spf-dkim-unauthenticated");
  }

  return { junk: reasons.length > 0, reasons };
}
