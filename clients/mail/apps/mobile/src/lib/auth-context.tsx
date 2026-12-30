import { createContext, useContext, useEffect, useMemo, useState } from "react";
import type { PropsWithChildren } from "react";
import type { TokenResponse } from "expo-auth-session";
import {
  clearAuthSession,
  normalizeTokenResponse,
  readAuthSession,
  writeAuthSession,
  type StoredAuthSession,
} from "./auth-store";
import { refreshStoredAuthorization, resetBrowserJmapClient } from "./jmap-client";

type AuthStatus = "loading" | "anonymous" | "authenticated";

interface AuthContextValue {
  session: StoredAuthSession | null;
  status: AuthStatus;
  applyTokenResponse: (response: TokenResponse) => Promise<void>;
  refresh: () => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: PropsWithChildren) {
  const [session, setSession] = useState<StoredAuthSession | null>(null);
  const [status, setStatus] = useState<AuthStatus>("loading");

  useEffect(() => {
    let active = true;

    async function bootstrap() {
      try {
        const stored = await readAuthSession();
        if (!stored) {
          if (active) {
            setSession(null);
            setStatus("anonymous");
          }
          return;
        }

        const next = stored.refreshToken ? await refreshStoredAuthorization(stored).catch(() => stored) : stored;
        if (active) {
          setSession(next);
          setStatus("authenticated");
        }
      } catch {
        await clearAuthSession();
        resetBrowserJmapClient();
        if (active) {
          setSession(null);
          setStatus("anonymous");
        }
      }
    }

    void bootstrap();

    return () => {
      active = false;
    };
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      status,
      async applyTokenResponse(response) {
        const next = normalizeTokenResponse(response, session);
        await writeAuthSession(next);
        resetBrowserJmapClient();
        setSession(next);
        setStatus("authenticated");
      },
      async refresh() {
        const next = await refreshStoredAuthorization(session);
        resetBrowserJmapClient();
        setSession(next);
        setStatus("authenticated");
      },
      async signOut() {
        await clearAuthSession();
        resetBrowserJmapClient();
        setSession(null);
        setStatus("anonymous");
      },
    }),
    [session, status],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }

  return context;
}
