"use client";

import { useEffect } from "react";
import type { MailHydrationPayload } from "./MailShellContext";
import { useMailShell } from "./MailShellContext";

export function MailShellHydrator(payload: MailHydrationPayload) {
  const { hydrate } = useMailShell();

  useEffect(() => {
    hydrate(payload);
  }, [hydrate, payload]);

  return null;
}
