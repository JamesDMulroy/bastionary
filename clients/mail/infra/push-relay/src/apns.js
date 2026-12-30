// APNs HTTP/2 token-based transport.
// Credentials via env: APNS_KEY_ID, APNS_TEAM_ID, APNS_BUNDLE_ID, APNS_KEY_P8 (PEM contents).
// Production should pin a worker pool; this is the minimal shape.

const APNS_HOST =
  process.env.APNS_ENV === "production"
    ? "https://api.push.apple.com"
    : "https://api.sandbox.push.apple.com";

let cachedJwt = null;
let cachedJwtIssuedAt = 0;

async function buildJwt() {
  // APNs JWTs expire after 60 minutes; we refresh after 50.
  const now = Math.floor(Date.now() / 1000);
  if (cachedJwt && now - cachedJwtIssuedAt < 50 * 60) return cachedJwt;

  const keyId = process.env.APNS_KEY_ID;
  const teamId = process.env.APNS_TEAM_ID;
  const p8 = process.env.APNS_KEY_P8;
  if (!keyId || !teamId || !p8) {
    throw new Error("APNs credentials missing (APNS_KEY_ID/TEAM_ID/KEY_P8)");
  }

  const { createSign, createPrivateKey } = await import("node:crypto");
  const header = Buffer.from(JSON.stringify({ alg: "ES256", kid: keyId })).toString("base64url");
  const payload = Buffer.from(JSON.stringify({ iss: teamId, iat: now })).toString("base64url");
  const signingInput = `${header}.${payload}`;

  const key = createPrivateKey(p8);
  const signer = createSign("SHA256");
  signer.update(signingInput);
  signer.end();
  const signature = signer.sign({ key, dsaEncoding: "ieee-p1363" }).toString("base64url");

  cachedJwt = `${signingInput}.${signature}`;
  cachedJwtIssuedAt = now;
  return cachedJwt;
}

export async function sendApns(deviceToken, payload) {
  const bundleId = process.env.APNS_BUNDLE_ID ?? "com.bastionary.mail";
  const jwt = await buildJwt();

  const body = JSON.stringify({
    aps: { "content-available": 1, sound: "default" },
    bastionary: payload,
  });

  const response = await fetch(`${APNS_HOST}/3/device/${deviceToken}`, {
    method: "POST",
    headers: {
      authorization: `bearer ${jwt}`,
      "apns-topic": bundleId,
      "apns-push-type": "background",
      "apns-priority": "5",
      "content-type": "application/json",
    },
    body,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`APNs ${response.status}: ${text}`);
  }
  return { ok: true };
}
