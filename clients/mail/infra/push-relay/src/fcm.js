// FCM HTTP v1 transport. Credentials via env: FCM_PROJECT_ID, FCM_SERVICE_ACCOUNT_JSON.
// Service account JSON is exchanged for a short-lived OAuth token via the
// Google token endpoint (https://oauth2.googleapis.com/token).

let cachedToken = null;
let cachedTokenExpiry = 0;

async function getAccessToken() {
  const now = Math.floor(Date.now() / 1000);
  if (cachedToken && now < cachedTokenExpiry - 60) return cachedToken;

  const raw = process.env.FCM_SERVICE_ACCOUNT_JSON;
  if (!raw) throw new Error("FCM_SERVICE_ACCOUNT_JSON missing");
  const sa = JSON.parse(raw);

  const { createSign, createPrivateKey } = await import("node:crypto");
  const header = Buffer.from(JSON.stringify({ alg: "RS256", typ: "JWT" })).toString("base64url");
  const claim = Buffer.from(
    JSON.stringify({
      iss: sa.client_email,
      scope: "https://www.googleapis.com/auth/firebase.messaging",
      aud: "https://oauth2.googleapis.com/token",
      iat: now,
      exp: now + 3600,
    }),
  ).toString("base64url");
  const signingInput = `${header}.${claim}`;
  const key = createPrivateKey(sa.private_key);
  const signer = createSign("SHA256");
  signer.update(signingInput);
  signer.end();
  const signature = signer.sign(key).toString("base64url");
  const assertion = `${signingInput}.${signature}`;

  const tokenRes = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer",
      assertion,
    }),
  });
  if (!tokenRes.ok) throw new Error(`FCM token exchange ${tokenRes.status}`);
  const tokenJson = await tokenRes.json();
  cachedToken = tokenJson.access_token;
  cachedTokenExpiry = now + tokenJson.expires_in;
  return cachedToken;
}

export async function sendFcm(deviceToken, payload) {
  const projectId = process.env.FCM_PROJECT_ID;
  if (!projectId) throw new Error("FCM_PROJECT_ID missing");

  const accessToken = await getAccessToken();
  const body = JSON.stringify({
    message: {
      token: deviceToken,
      data: { bastionary: JSON.stringify(payload) },
      android: { priority: "HIGH" },
    },
  });

  const response = await fetch(
    `https://fcm.googleapis.com/v1/projects/${projectId}/messages:send`,
    {
      method: "POST",
      headers: {
        authorization: `Bearer ${accessToken}`,
        "content-type": "application/json",
      },
      body,
    },
  );
  if (!response.ok) {
    const text = await response.text();
    throw new Error(`FCM ${response.status}: ${text}`);
  }
  return { ok: true };
}
