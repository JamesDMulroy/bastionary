import { describe, expect, it } from "vitest";
// The real JMAP handlers and store from servers/mail, so the client is checked
// against what the mail server actually answers.
import { dispatch } from "../../../../../servers/mail/src/jmap/dispatch.mjs";
import { createForwardingHandlers } from "../../../../../servers/mail/src/jmap/methods/forwarding.mjs";
import { createMemoryStore } from "../../../../../servers/mail/src/store/memoryStore.mjs";
import {
  ForwardingError,
  getForwarding,
  reasonText,
  setForwarding,
  verifyForwarding,
  type ForwardingInvoker,
} from "../src/lib/mail/forwarding";

const DEST = "alice.home@elsewhere.example";

function server(code = "246810") {
  const store = createMemoryStore();
  const account = store.createAccount({ id: "acct-alice", email: "alice@mail.example.net" });
  const sent: Array<{ rcptTo: string[]; raw: string }> = [];
  const handlers = createForwardingHandlers(store, {
    transport: { send: async (m: { rcptTo: string[]; raw: string }) => { sent.push(m); return { code: 250, text: "ok" }; } },
    newCode: () => code,
  });
  const client: ForwardingInvoker = {
    invoke: (methodCalls) =>
      dispatch({ methodCalls }, handlers, { accountId: account.id }) as ReturnType<ForwardingInvoker["invoke"]>,
  };
  return { client, sent };
}

describe("forwarding client", () => {
  it("starts with nothing forwarded", async () => {
    const f = await getForwarding(server().client);
    expect(f).toMatchObject({ address: null, verified: false, pendingAddress: null, keepCopy: true, ok: true });
  });

  it("mails a code and forwards only after it is entered", async () => {
    const { client, sent } = server("135790");
    const asked = await setForwarding(client, DEST, false);
    expect(asked).toMatchObject({ ok: true, pendingAddress: DEST, address: null });
    expect(sent).toHaveLength(1);
    expect(sent[0].rcptTo).toEqual([DEST]);

    const wrong = await verifyForwarding(client, "000000");
    expect(wrong).toMatchObject({ ok: false, reason: "wrong_code", address: null });

    const done = await verifyForwarding(client, "135790");
    expect(done).toMatchObject({ ok: true, address: DEST, verified: true, keepCopy: false, pendingAddress: null });
  });

  it("reports a refused address as a reason, not an exception", async () => {
    const r = await setForwarding(server().client, "alice@mail.example.net");
    expect(r.ok).toBe(false);
    expect(reasonText(r.reason)).toBe("That is one of your own addresses.");
  });

  it("stops forwarding when the address is cleared", async () => {
    const { client } = server("112233");
    await setForwarding(client, DEST);
    await verifyForwarding(client, "112233");
    const off = await setForwarding(client, null);
    expect(off).toMatchObject({ ok: true, address: null, verified: false });
  });

  it("raises a method error as ForwardingError", async () => {
    const handlers = createForwardingHandlers(createMemoryStore(), {});
    const noAccount: ForwardingInvoker = {
      invoke: (methodCalls) => dispatch({ methodCalls }, handlers, {}) as ReturnType<ForwardingInvoker["invoke"]>,
    };
    await expect(getForwarding(noAccount)).rejects.toBeInstanceOf(ForwardingError);
    await expect(getForwarding(noAccount)).rejects.toMatchObject({ type: "accountNotFound" });
  });

  it("has a sentence for every refusal and a fallback", () => {
    for (const r of ["empty", "bad_syntax", "too_long", "self", "rate_limited", "cannot_send", "wrong_code", "too_many_attempts", "no_pending_code"]) {
      expect(reasonText(r)).not.toBe("The mail server refused the change.");
    }
    expect(reasonText("weird")).toBe("The mail server refused the change.");
    expect(reasonText(null)).toBe("");
  });
});
