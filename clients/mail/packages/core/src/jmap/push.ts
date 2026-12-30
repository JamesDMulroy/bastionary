import { type JMAPAuth, buildAuthorizationHeader } from "./session";
import type { JMAPSession, PushStateChangePayload } from "./types";

type FetchLike = typeof fetch;

export interface JMAPPushOpenEvent {
  type: "open";
}

export interface JMAPPushReconnectEvent {
  type: "reconnect";
  delayMs: number;
}

export interface JMAPPushErrorEvent {
  type: "error";
  error: Error;
}

export interface JMAPPushRawEvent {
  type: "raw";
  event: string;
  data: string;
  id?: string | undefined;
}

export interface JMAPPushStateEvent {
  type: "state";
  payload: PushStateChangePayload;
  eventId?: string | undefined;
}

export interface JMAPMailboxStateEvent {
  type: "mailboxState";
  accountId: string;
  state: string;
  eventId?: string | undefined;
}

export interface JMAPEmailStateEvent {
  type: "emailState";
  accountId: string;
  state: string;
  eventId?: string | undefined;
}

export interface JMAPThreadStateEvent {
  type: "threadState";
  accountId: string;
  state: string;
  eventId?: string | undefined;
}

export interface JMAPEmailDeliveryStateEvent {
  type: "emailDeliveryState";
  accountId: string;
  state: string;
  eventId?: string | undefined;
}

export type JMAPPushEvent =
  | JMAPPushOpenEvent
  | JMAPPushReconnectEvent
  | JMAPPushErrorEvent
  | JMAPPushRawEvent
  | JMAPPushStateEvent
  | JMAPMailboxStateEvent
  | JMAPEmailStateEvent
  | JMAPThreadStateEvent
  | JMAPEmailDeliveryStateEvent;

type EventListener<T extends JMAPPushEvent = JMAPPushEvent> = (event: T) => void;

export interface JMAPPushClientOptions {
  fetchImpl?: FetchLike | undefined;
  auth?: JMAPAuth | undefined;
  authHeader?: string | undefined;
  closeAfter?: number | undefined;
  ping?: number | undefined;
  maxReconnectDelayMs?: number | undefined;
  initialReconnectDelayMs?: number | undefined;
}

function buildEventSourceUrl(
  template: string,
  lastEventId: string | undefined,
  options: JMAPPushClientOptions,
): string {
  const values: Record<string, string> = {
    closeafter: options.closeAfter ? String(options.closeAfter) : "900",
    ping: options.ping ? String(options.ping) : "60",
    types: "Mailbox,Email,Thread,EmailDelivery",
    lastEventId: lastEventId ?? "",
  };

  return template.replace(/\{([^}]+)\}/g, (_, key: string) => values[key] ?? "");
}

function parseEventData(raw: string): PushStateChangePayload | null {
  try {
    const parsed = JSON.parse(raw) as unknown;
    if (
      typeof parsed === "object" &&
      parsed !== null &&
      "changed" in parsed &&
      typeof (parsed as { changed?: unknown }).changed === "object"
    ) {
      return parsed as PushStateChangePayload;
    }
  } catch {
    return null;
  }

  return null;
}

export class JMAPPushClient {
  private readonly session: JMAPSession;
  private readonly fetchImpl: FetchLike;
  private readonly auth?: JMAPAuth | undefined;
  private readonly authHeader?: string | undefined;
  private readonly closeAfter?: number | undefined;
  private readonly ping?: number | undefined;
  private readonly maxReconnectDelayMs: number;
  private readonly initialReconnectDelayMs: number;
  private readonly listeners = new Map<JMAPPushEvent["type"], Set<EventListener>>();
  private abortController: AbortController | null = null;
  private stopped = true;
  private reconnectAttempt = 0;
  private lastEventId: string | undefined;

  constructor(session: JMAPSession, options: JMAPPushClientOptions = {}) {
    this.session = session;
    this.fetchImpl = options.fetchImpl ?? ((...args) => fetch(...args));
    this.auth = options.auth;
    this.authHeader = options.authHeader;
    this.closeAfter = options.closeAfter;
    this.ping = options.ping;
    this.maxReconnectDelayMs = options.maxReconnectDelayMs ?? 30000;
    this.initialReconnectDelayMs = options.initialReconnectDelayMs ?? 1000;
  }

  on<T extends JMAPPushEvent["type"]>(
    type: T,
    listener: EventListener<Extract<JMAPPushEvent, { type: T }>>,
  ): () => void {
    const listeners = this.listeners.get(type) ?? new Set<EventListener>();
    listeners.add(listener as EventListener);
    this.listeners.set(type, listeners);
    return () => {
      listeners.delete(listener as EventListener);
    };
  }

  start(): void {
    if (!this.stopped) {
      return;
    }

    this.stopped = false;
    void this.connect();
  }

  stop(): void {
    this.stopped = true;
    this.abortController?.abort();
    this.abortController = null;
  }

  private emit(event: JMAPPushEvent): void {
    const listeners = this.listeners.get(event.type);
    if (!listeners) {
      return;
    }

    for (const listener of listeners) {
      listener(event);
    }
  }

  private scheduleReconnect(): void {
    if (this.stopped) {
      return;
    }

    const delayMs = Math.min(
      this.initialReconnectDelayMs * 2 ** this.reconnectAttempt,
      this.maxReconnectDelayMs,
    );
    this.reconnectAttempt += 1;
    this.emit({ type: "reconnect", delayMs });
    setTimeout(() => {
      if (!this.stopped) {
        void this.connect();
      }
    }, delayMs);
  }

  private async connect(): Promise<void> {
    this.abortController = new AbortController();
    try {
      const headers = new Headers();
      headers.set("Accept", "text/event-stream");
      const authorization = buildAuthorizationHeader(this.auth, this.authHeader);
      if (authorization) {
        headers.set("Authorization", authorization);
      }

      const response = await this.fetchImpl(
        buildEventSourceUrl(this.session.eventSourceUrl, this.lastEventId, {
          closeAfter: this.closeAfter,
          ping: this.ping,
        }),
        {
          method: "GET",
          headers,
          signal: this.abortController.signal,
        },
      );

      if (!response.ok || !response.body) {
        throw new Error(`JMAP push stream failed with ${response.status}.`);
      }

      this.reconnectAttempt = 0;
      this.emit({ type: "open" });
      await this.readEventStream(response.body);
      if (!this.stopped) {
        this.scheduleReconnect();
      }
    } catch (error) {
      if (this.stopped) {
        return;
      }

      this.emit({
        type: "error",
        error: error instanceof Error ? error : new Error(String(error)),
      });
      this.scheduleReconnect();
    }
  }

  private async readEventStream(stream: ReadableStream<Uint8Array>): Promise<void> {
    const reader = stream.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let currentEvent = "message";
    let currentData = "";
    let currentId: string | undefined;

    const dispatch = (): void => {
      if (!currentData) {
        currentEvent = "message";
        currentId = undefined;
        return;
      }

      const rawData = currentData.endsWith("\n") ? currentData.slice(0, -1) : currentData;
      this.emit({
        type: "raw",
        event: currentEvent,
        data: rawData,
        id: currentId,
      });

      const payload = parseEventData(rawData);
      if (payload) {
        this.emit({ type: "state", payload, eventId: currentId });
        for (const [accountId, changed] of Object.entries(payload.changed)) {
          if (changed.Mailbox) {
            this.emit({
              type: "mailboxState",
              accountId,
              state: changed.Mailbox,
              eventId: currentId,
            });
          }
          if (changed.Email) {
            this.emit({ type: "emailState", accountId, state: changed.Email, eventId: currentId });
          }
          if (changed.Thread) {
            this.emit({
              type: "threadState",
              accountId,
              state: changed.Thread,
              eventId: currentId,
            });
          }
          if (changed.EmailDelivery) {
            this.emit({
              type: "emailDeliveryState",
              accountId,
              state: changed.EmailDelivery,
              eventId: currentId,
            });
          }
        }
      }

      if (currentId) {
        this.lastEventId = currentId;
      }

      currentEvent = "message";
      currentData = "";
      currentId = undefined;
    };

    while (true) {
      const result = await reader.read();
      if (result.done) {
        dispatch();
        break;
      }

      buffer += decoder.decode(result.value, { stream: true });
      let lineBreakIndex = buffer.indexOf("\n");
      while (lineBreakIndex !== -1) {
        const rawLine = buffer.slice(0, lineBreakIndex).replace(/\r$/, "");
        buffer = buffer.slice(lineBreakIndex + 1);

        if (rawLine === "") {
          dispatch();
        } else if (rawLine.startsWith(":")) {
          // comment / heartbeat
        } else if (rawLine.startsWith("event:")) {
          currentEvent = rawLine.slice("event:".length).trim();
        } else if (rawLine.startsWith("data:")) {
          currentData += `${rawLine.slice("data:".length).trimStart()}\n`;
        } else if (rawLine.startsWith("id:")) {
          currentId = rawLine.slice("id:".length).trim();
        }

        lineBreakIndex = buffer.indexOf("\n");
      }
    }
  }
}
