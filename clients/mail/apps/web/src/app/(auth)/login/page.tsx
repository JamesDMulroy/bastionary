"use client";

import { useSession } from "@/lib/auth/client-session";
import {
  buildAuthorizeUrl,
  createOAuthNonce,
  createOAuthState,
  createPkcePair,
} from "@bastionary-mail/core";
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

  // Browser copies are optional: when they are not built in, ask this
  // server, which reads BASTIONARY_OIDC_* and discovers the endpoints.
  async function loadSignInConfig() {
    let clientId = process.env.NEXT_PUBLIC_BASTIONARY_OIDC_CLIENT_ID?.trim() || undefined;
    let authorizationEndpoint =
      process.env.NEXT_PUBLIC_BASTIONARY_OIDC_AUTHORIZE_ENDPOINT?.trim() || undefined;
    let scope = process.env.NEXT_PUBLIC_BASTIONARY_OIDC_SCOPE?.trim() || undefined;
    if (!clientId || !authorizationEndpoint) {
      const response = await fetch("/api/auth/oidc-config", { cache: "no-store" });
      if (!response.ok) {
        throw new Error(
          "Could not reach your Bastionary server. Check BASTIONARY_OIDC_ISSUER on the mail web server.",
        );
      }
      const cfg = (await response.json()) as {
        authorizationEndpoint?: string;
        clientId?: string;
        scope?: string;
      };
      clientId ??= cfg.clientId;
      authorizationEndpoint ??= cfg.authorizationEndpoint;
      scope ??= cfg.scope;
    }
    return { clientId, authorizationEndpoint, scope: scope ?? "openid profile email offline_access" };
  }

  async function handleLogin() {
    setLoading(true);
    setError(null);

    try {
      const { clientId, authorizationEndpoint, scope } = await loadSignInConfig();
      if (!clientId || !authorizationEndpoint) {
        throw new Error("Sign-in is not set up: set BASTIONARY_OIDC_CLIENT_ID on the mail web server.");
      }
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
