"use client";

import type { Email } from "@bastionary-mail/core";
import { createContext, useContext, useMemo, useState } from "react";
import { Composer, type ComposerMode, type ComposerSeed } from "./Composer";

interface ComposerContextValue {
  open: (mode: ComposerMode, source?: Email | null) => void;
  close: () => void;
  isOpen: boolean;
}

const ComposerContext = createContext<ComposerContextValue | null>(null);

export function ComposerProvider({ children }: { children: React.ReactNode }) {
  const [seed, setSeed] = useState<ComposerSeed | null>(null);

  const value = useMemo<ComposerContextValue>(
    () => ({
      open(mode, source = null) {
        setSeed({ mode, source });
      },
      close() {
        setSeed(null);
      },
      isOpen: seed !== null,
    }),
    [seed],
  );

  return (
    <ComposerContext.Provider value={value}>
      {children}
      {seed ? <Composer seed={seed} onClose={() => setSeed(null)} /> : null}
    </ComposerContext.Provider>
  );
}

export function useComposer(): ComposerContextValue {
  const context = useContext(ComposerContext);
  if (!context) {
    throw new Error("useComposer must be used inside ComposerProvider.");
  }
  return context;
}
