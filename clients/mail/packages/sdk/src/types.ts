// SDK surface types. Phase 5 skeleton — design pending owner's review of
// docs/sdk-design-questions.md.

export interface TenantContext {
  tenantId: string;
  baseUrl: string;
  authToken: string;
}

export type EmbedSurface = "inbox" | "thread" | "compose" | "search" | "settings";

export interface EmbedOptions {
  surface: EmbedSurface;
  tenant: TenantContext;
  theme?: "light" | "dark" | "system";
  density?: "comfortable" | "compact";
  features?: Partial<FeatureToggles>;
}

export interface FeatureToggles {
  attachments: boolean;
  pgp: boolean;
  rules: boolean;
  snooze: boolean;
  labels: boolean;
  keyboardShortcuts: boolean;
}

export interface EmbedHandle {
  unmount(): void;
  setTheme(theme: "light" | "dark" | "system"): void;
  on<E extends keyof EmbedEvents>(event: E, handler: EmbedEvents[E]): () => void;
}

export interface EmbedEvents {
  ready: () => void;
  unread: (count: number) => void;
  threadSelected: (threadId: string) => void;
  composeSubmitted: (messageId: string) => void;
  error: (err: Error) => void;
}
