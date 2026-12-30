# @bastionary/mail-sdk

Embeddable mail SDK skeleton. Lets apps on a self-hosted Bastionary embed Bastionary Mail
surfaces (inbox, thread, compose, search, settings) inside their own apps.

## Status

**v0.0.1 — skeleton only.** The package compiles, exports the public type
surface, and throws on `mount()` with a clear message explaining that the
embed API is not designed yet.

## Open questions (must be answered before v0.0.2)

The embed API is not designed yet; `mount()` throws until it is.

## Surface (planned)

```ts
import { mount, tenant } from "@bastionary/mail-sdk";

const handle = mount(
  { el: document.getElementById("mail-root")! },
  {
    surface: "inbox",
    tenant: tenant({
      tenantId: "acme",
      baseUrl: "https://mail-tenant.example.com",
      authToken: "...",
    }),
    theme: "system",
    density: "comfortable",
  },
);

handle.on("unread", (n) => console.log("unread:", n));
handle.on("threadSelected", (id) => console.log("thread:", id));

// later
handle.unmount();
```

## Build

```sh
pnpm --filter @bastionary/mail-sdk build
```
