"use client";

import {
  createContext,
  createElement,
  startTransition,
  useContext,
  useEffect,
  useEffectEvent,
  useMemo,
  useState,
} from "react";
import type { PublicSession } from "./types";

interface AuthContextValue {
  session: PublicSession | null;
  status: "authenticated" | "anonymous" | "refreshing";
  refreshSession: () => Promise<PublicSession | null>;
  setSession: (session: PublicSession | null) => void;
  signOut: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

async function refreshSessionRequest(): Promise<PublicSession | null> {
  const response = await fetch("/api/auth/refresh", {
    method: "POST",
    credentials: "include",
    cache: "no-store",
  });

  if (response.status === 401) {
    return null;
  }

  if (!response.ok) {
    throw new Error(`Session refresh failed (${response.status}).`);
  }

  const payload = (await response.json()) as { session: PublicSession | null };
  return payload.session;
}

export function AuthProvider({
  children,
  initialSession,
}: {
  children: React.ReactNode;
  initialSession: PublicSession | null;
}) {
  const [session, setSession] = useState<PublicSession | null>(initialSession);
  const [status, setStatus] = useState<AuthContextValue["status"]>(
    initialSession ? "authenticated" : "anonymous",
  );

  const refreshIfExpiringSoon = useEffectEvent(async () => {
    if (!session) {
      return;
    }

    const expiresAt = new Date(session.expiresAt).getTime();
    if (Number.isNaN(expiresAt) || expiresAt - Date.now() > 60_000) {
      return;
    }

    setStatus("refreshing");

    try {
      const refreshed = await refreshSessionRequest();
      startTransition(() => {
        setSession(refreshed);
        setStatus(refreshed ? "authenticated" : "anonymous");
      });
    } catch {
      startTransition(() => {
        setSession(null);
        setStatus("anonymous");
      });
    }
  });

  useEffect(() => {
    void refreshIfExpiringSoon();

    function handleVisibilityChange() {
      if (document.visibilityState === "visible") {
        void refreshIfExpiringSoon();
      }
    }

    document.addEventListener("visibilitychange", handleVisibilityChange);
    return () => document.removeEventListener("visibilitychange", handleVisibilityChange);
  }, [refreshIfExpiringSoon]);

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      status,
      setSession(nextSession) {
        startTransition(() => {
          setSession(nextSession);
          setStatus(nextSession ? "authenticated" : "anonymous");
        });
      },
      async refreshSession() {
        setStatus("refreshing");
        try {
          const refreshed = await refreshSessionRequest();
          startTransition(() => {
            setSession(refreshed);
            setStatus(refreshed ? "authenticated" : "anonymous");
          });
          return refreshed;
        } catch {
          startTransition(() => {
            setSession(null);
            setStatus("anonymous");
          });
          return null;
        }
      },
      signOut() {
        // POST, so a link or image on another page cannot sign you out.
        void fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" }).finally(() => {
          window.location.assign("/login");
        });
      },
    }),
    [session, status],
  );

  return createElement(AuthContext.Provider, { value }, children);
}

export function useSession(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useSession must be used inside AuthProvider.");
  }
  return context;
}
