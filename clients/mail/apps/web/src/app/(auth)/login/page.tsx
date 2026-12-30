"use client";

import { useSession } from "@/lib/auth/client-session";
import {
  buildAuthorizeUrl,
  createOAuthNonce,
  createOAuthState,
  createPkcePair,
} from "@bastionarymail/core";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { safeNextPath } from "@/lib/auth/next-path";

const COOKIE_MAX_AGE = 60 * 10;

function setBrowserCookie(name: string, value: string) {
  const secure = window.location.protocol === "https:" ? "; Secure" : "";
  document.cookie = `${name}=${encodeURIComponent(value)}; Max-Age=${COOKIE_MAX_AGE}; Path=/; SameSite=Lax${secure}`;
}

export default function LoginPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { session, status } = useSession();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!session) {
      return;
    }

    router.replace(safeNextPath(searchParams.get("next")));
  }, [router, searchParams, session]);

  const clientId = process.env.NEXT_PUBLIC_BASTIONARY_OIDC_CLIENT_ID;
  const authorizationEndpoint = process.env.NEXT_PUBLIC_BASTIONARY_OIDC_AUTHORIZE_ENDPOINT;
  const scope =
    process.env.NEXT_PUBLIC_BASTIONARY_OIDC_SCOPE ?? "openid profile email offline_access";

  async function handleLogin() {
    if (!clientId || !authorizationEndpoint) {
      setError(
        "Missing NEXT_PUBLIC_BASTIONARY_OIDC_CLIENT_ID or NEXT_PUBLIC_BASTIONARY_OIDC_AUTHORIZE_ENDPOINT.",
      );
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const { codeVerifier, codeChallenge } = await createPkcePair();
      const state = createOAuthState();
      const nonce = createOAuthNonce();
      const nextPath = safeNextPath(searchParams.get("next"));
      const redirectUri = new URL("/api/auth/callback", window.location.origin).toString();

      setBrowserCookie("bm_pkce_verifier", codeVerifier);
      setBrowserCookie("bm_oauth_state", state);
      setBrowserCookie("bm_oauth_nonce", nonce);
      setBrowserCookie("bm_auth_next", nextPath);

      const authorizeUrl = buildAuthorizeUrl({
        authorizationEndpoint,
        clientId,
        redirectUri,
        scope,
        state,
        nonce,
        codeChallenge,
        extraParams: {
          prompt: "login",
        },
      });

      window.location.assign(authorizeUrl);
    } catch (loginError: unknown) {
      setError(
        loginError instanceof Error
          ? loginError.message
          : "Unable to start the Bastionary sign-in flow.",
      );
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-10">
      <div className="w-full max-w-lg rounded-[2rem] border border-[var(--bm-border)] bg-[rgba(9,18,31,0.78)] p-10 shadow-[var(--bm-shadow)] backdrop-blur">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-[var(--bm-fg-muted)]">
          Bastionary Mail
        </p>
        <h1 className="mt-4 text-4xl font-semibold tracking-tight text-[var(--bm-fg)]">
          Fast mail. Private by default.
        </h1>
        <p className="mt-4 text-base text-[var(--bm-fg-muted)]">
          Use Bastionary identity to enter the JMAP-backed mailbox without exposing tokens to the
          browser.
        </p>
        <button
          type="button"
          className="mt-8 w-full rounded-full bg-[linear-gradient(135deg,_var(--bm-brand),_var(--bm-accent))] px-6 py-4 text-base font-semibold text-slate-950 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-70"
          disabled={loading || status === "refreshing"}
          onClick={() => void handleLogin()}
        >
          {loading ? "Redirecting…" : "Sign in with Bastionary"}
        </button>
        {searchParams.get("error") ? (
          <p className="mt-4 text-sm text-[var(--bm-danger)]">
            {searchParams.get("error") === "state_mismatch"
              ? "The sign-in state could not be verified. Start the Bastionary login flow again."
              : searchParams.get("error") === "token_exchange_failed"
                ? "Bastionary sign-in completed, but the token exchange failed."
                : searchParams.get("error") === "id_token_invalid"
                  ? "The Bastionary identity token failed verification (signature, issuer, audience, expiry, or nonce). This can indicate a misconfigured client or a clock-skew problem — try again, and if it persists check BASTIONARY_OIDC_CLIENT_ID and BASTIONARY_OIDC_JWKS_URI."
                  : `Authentication failed: ${searchParams.get("error")}`}
          </p>
        ) : null}
        {error ? <p className="mt-4 text-sm text-[var(--bm-danger)]">{error}</p> : null}
      </div>
    </main>
  );
}
