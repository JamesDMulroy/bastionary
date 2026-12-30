import assert from "node:assert/strict";
import { test } from "node:test";
import { createHandlers } from "./handlers.mjs";
import { dispatch } from "./dispatch.mjs";
import { createMemoryStore } from "../store/memoryStore.mjs";

function seed(sendLimits) {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "me@mail.example.net", oidcSubject: "s" });
  const drafts = store.createMailbox(acct.id, { name: "Drafts", role: "drafts" });
  const identity = store.addIdentity(acct.id, { email: "me@mail.example.net", name: "Me" });
  const sent = [];
  const transport = { send: async (m) => { sent.push(m); return { code: 250, text: "ok" }; } };
  const handlers = createHandlers(store, { transport, sendLimits });
  const call = (mc) => dispatch({ using: [], methodCalls: mc }, handlers, { accountId: acct.id });
  return { call, drafts: drafts.id, identityId: identity.id, sent };
}

async function draft(ctx, n) {
  const out = await ctx.call([["Email/set", { create: { c: {
    mailboxIds: { [ctx.drafts]: true }, keywords: { $draft: true },
    from: [{ email: "me@mail.example.net" }], to: [{ email: "you@example.com" }], subject: `m${n}`,
    textBody: [{ partId: "t", type: "text/plain" }], bodyValues: { t: { value: "hi" } },
  } } }, "c"]]);
  return out.methodResponses[0][1].created.c.id;
}

async function submit(ctx, emailId, rcpts) {
  const out = await ctx.call([["EmailSubmission/set", { create: { s: { identityId: ctx.identityId, emailId,
    envelope: { mailFrom: { email: "me@mail.example.net" }, rcptTo: rcpts.map((email) => ({ email })) } } } }, "s"]]);
  return out.methodResponses[0][1];
}

test("a message with too many recipients is refused with tooManyRecipients", async () => {
  const ctx = seed({ maxRecipientsPerMessage: 2 });
  const res = await submit(ctx, await draft(ctx, 1), ["a@example.com", "b@example.com", "c@example.com"]);
  assert.equal(res.notCreated.s.type, "tooManyRecipients");
  assert.equal(res.notCreated.s.maxRecipients, 2);
  assert.equal(ctx.sent.length, 0);
});

test("sends past the hourly cap are refused with rateLimit", async () => {
  const ctx = seed({ perHour: 1 });
  assert.ok((await submit(ctx, await draft(ctx, 1), ["a@example.com"])).created.s);
  const res = await submit(ctx, await draft(ctx, 2), ["a@example.com"]);
  assert.equal(res.notCreated.s.type, "rateLimit");
  assert.equal(ctx.sent.length, 1);
});

test("no sendLimits means no caps", async () => {
  const ctx = seed(null);
  for (let i = 0; i < 3; i++) assert.ok((await submit(ctx, await draft(ctx, i), ["a@example.com", "b@example.com"])).created.s);
});
