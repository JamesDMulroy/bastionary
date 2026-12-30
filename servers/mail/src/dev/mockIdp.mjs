// Local mock OIDC identity provider — for autonomous real-UI verification ONLY.
//
// The web app is IdP-agnostic (verifies access tokens via createRemoteJWKSet against
// OIDC_JWKS_URI, RS256, iss/aud). This stands up a throwaway RSA keypair + the two
// discovery endpoints the app needs, and mints RS256 JWTs the app will accept. The
// genuinely owner-gated piece (real Bastionary OIDC) is the ONLY thing mocked; the
// Next.js UI, core JMAPClient, and our mail server under test are all real.
//
// Not a production path. No third-party deps — node:crypto only.

import { createServer } from "node:http";
import { createPublicKey, createPrivateKey, generateKeyPairSync, sign as cryptoSign } from "node:crypto";

const b64url = (buf) => Buffer.from(buf).toString("base64url");
const jsonB64url = (obj) => b64url(JSON.stringify(obj));

const KID = "bastionary-mail-dev-key-1";

/**
 * Create the IdP signer (keypair + mintToken) without starting a server.
 * @param {{issuer:string, audience:string}} cfg
 */
export function createSigner({ issuer, audience }) {
  const { publicKey, privateKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
  const publicKeyPem = publicKey.export({ type: "spki", format: "pem" }).toString();

  const publicJwk = { ...publicKey.export({ format: "jwk" }), kid: KID, use: "sig", alg: "RS256" };

  // Mint an RS256 JWT for a user. exp defaults to ~1h from `iatMs` (injectable for tests).
  const mintToken = ({ sub, email = null, emailVerified = null, name = null, iatMs = 0, ttlSeconds = 3600 } = {}) => {
    const iat = Math.floor(iatMs / 1000);
    const header = { alg: "RS256", kid: KID, typ: "JWT" };
    const payload = {
      iss: issuer,
      aud: audience,
      sub,
      ...(email ? { email } : {}),
      ...(emailVerified === null ? {} : { email_verified: emailVerified }),
      ...(name ? { name } : {}),
      iat,
      exp: iat + ttlSeconds,
    };
    const signingInput = `${jsonB64url(header)}.${jsonB64url(payload)}`;
    const signature = cryptoSign("RSA-SHA256", Buffer.from(signingInput), privateKey);
    return `${signingInput}.${b64url(signature)}`;
  };

  return { issuer, audience, publicKey, privateKey, publicKeyPem, publicJwk, kid: KID, mintToken };
}

/**
 * Start the mock IdP HTTP server on `port` (0 = ephemeral). Resolves the real base
 * URL once listening, and rebuilds the signer bound to that concrete issuer so the
 * `iss` claim matches what the web app's OIDC discovery reports.
 */
export function startMockIdp({ port = 0, host = "127.0.0.1", audience = "bastionary-mail" } = {}) {
  return new Promise((resolve) => {
    // Bind the signer after we know the port (issuer must equal the served base URL).
    let signer = createSigner({ issuer: `http://${host}:0`, audience });
    const server = createServer((req, res) => {
      const url = new URL(req.url ?? "/", signer.issuer);
      const jsonOut = (obj) => {
        const body = JSON.stringify(obj);
        res.writeHead(200, { "Content-Type": "application/json", "Content-Length": Buffer.byteLength(body) });
        res.end(body);
      };
      if (url.pathname === "/.well-known/openid-configuration") {
        return jsonOut({
          issuer: signer.issuer,
          authorization_endpoint: `${signer.issuer}/authorize`,
          token_endpoint: `${signer.issuer}/token`,
          jwks_uri: `${signer.issuer}/jwks`,
        });
      }
      if (url.pathname === "/jwks") {
        return jsonOut({ keys: [signer.publicJwk] });
      }
      res.writeHead(404, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: "not_found" }));
    });
    server.listen(port, host, () => {
      const issuer = `http://${host}:${server.address().port}`;
      signer = createSigner({ issuer, audience }); // rebind to the concrete issuer
      resolve({
        issuer,
        jwksUri: `${issuer}/jwks`,
        audience,
        mintToken: (claims) => signer.mintToken(claims),
        publicKeyPem: signer.publicKeyPem,
        close: () => new Promise((r) => server.close(r)),
      });
    });
  });
}

export { createPublicKey, createPrivateKey };
