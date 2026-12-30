"use client";

import type React from "react";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";

export default function CookieBanner(): React.ReactElement | null {
  const router = useRouter();
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const storedValue = localStorage.getItem("bastionarymail_cookie_consent");
    if (storedValue !== "accepted") {
      setVisible(true);
    }
  }, []);

  if (!visible) return null;

  return (
    <section
      aria-label="Cookie consent"
      style={{
        position: "fixed",
        bottom: 0,
        left: 0,
        right: 0,
        zIndex: 9999,
        display: "flex",
        flexWrap: "wrap",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "16px",
        padding: "16px 24px",
        background: "rgba(8, 17, 31, 0.95)",
        backdropFilter: "blur(12px)",
        borderTop: "1px solid rgba(140, 175, 228, 0.16)",
      }}
    >
      <span style={{ color: "var(--bm-fg)", fontSize: "0.875rem", flex: "1 1 240px" }}>
        We use cookies to improve your experience.
      </span>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
        <button
          type="button"
          onClick={() => {
            localStorage.setItem("bastionarymail_cookie_consent", "accepted");
            setVisible(false);
          }}
          style={{
            background: "var(--bm-brand)",
            color: "white",
            border: "none",
            borderRadius: "9999px",
            padding: "8px 20px",
            fontSize: "0.875rem",
            fontWeight: "500",
            cursor: "pointer",
          }}
        >
          Accept
        </button>
        <button
          type="button"
          onClick={() => {
            router.push("/settings/privacy");
          }}
          style={{
            background: "transparent",
            color: "var(--bm-fg-muted)",
            border: "1px solid rgba(140, 175, 228, 0.28)",
            borderRadius: "9999px",
            padding: "8px 20px",
            fontSize: "0.875rem",
            cursor: "pointer",
          }}
        >
          Manage
        </button>
      </div>
    </section>
  );
}
