"use client";

import { JMAPClient, type JMAPSession } from "@bastionary-mail/core";

// The proxy refuses calls without this header (see lib/api-version.ts). Kept here
// rather than imported, because api-version.ts pulls in next/server.
const API_VERSION_HEADERS = { "X-API-Version": "1.0.0" } as const;

async function fetchProxy<T>(input: RequestInfo | URL, init?: RequestInit): Promise<T> {
  const response = await fetch(input, {
    ...init,
    headers: { ...API_VERSION_HEADERS, ...(init?.headers as Record<string, string> | undefined) },
    credentials: "include",
    cache: "no-store",
  });

  if (response.status === 401) {
    const refreshResponse = await fetch("/api/auth/refresh", {
      method: "POST",
      credentials: "include",
      cache: "no-store",
    });

    if (refreshResponse.ok) {
      const retry = await fetch(input, {
        ...init,
        headers: { ...API_VERSION_HEADERS, ...(init?.headers as Record<string, string> | undefined) },
        credentials: "include",
        cache: "no-store",
      });

      if (!retry.ok) {
        throw new Error(`Proxy request failed: ${retry.status} ${await retry.text()}`);
      }

      return (await retry.json()) as T;
    }
  }

  if (!response.ok) {
    throw new Error(`Proxy request failed: ${response.status} ${await response.text()}`);
  }

  return (await response.json()) as T;
}

async function createProxySession(): Promise<JMAPSession> {
  return fetchProxy<JMAPSession>("/api/jmap/proxy");
}

let clientSingleton: Promise<JMAPClient> | null = null;

export async function createBrowserJmapClient(): Promise<JMAPClient> {
  const session = await createProxySession();

  return new JMAPClient(session, async (_input, init) => {
    const payload = typeof init?.body === "string" ? init.body : JSON.stringify(init?.body ?? {});
    const response = await fetch("/api/jmap/proxy", {
      method: "POST",
      headers: {
        ...API_VERSION_HEADERS,
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      credentials: "include",
      cache: "no-store",
      body: payload,
    });

    if (response.status === 401) {
      await fetch("/api/auth/refresh", {
        method: "POST",
        credentials: "include",
        cache: "no-store",
      });
      return fetch("/api/jmap/proxy", {
        method: "POST",
        headers: {
          ...API_VERSION_HEADERS,
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        credentials: "include",
        cache: "no-store",
        body: payload,
      });
    }

    return response;
  });
}

export async function getBrowserJmapClient(): Promise<JMAPClient> {
  clientSingleton ??= createBrowserJmapClient().catch((err) => {
    // Clear the cached rejection so the next caller retries fresh.
    clientSingleton = null;
    throw err;
  });
  return clientSingleton;
}

export interface UploadedBlob {
  accountId: string;
  blobId: string;
  type: string;
  size: number;
}

/** Upload one file through /api/jmap/upload; the server returns its blobId. */
export async function uploadAttachment(accountId: string, file: File): Promise<UploadedBlob> {
  return fetchProxy<UploadedBlob>(`/api/jmap/upload?accountId=${encodeURIComponent(accountId)}`, {
    method: "POST",
    headers: { "Content-Type": file.type || "application/octet-stream" },
    body: file,
  });
}
