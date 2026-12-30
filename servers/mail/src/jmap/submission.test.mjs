import assert from "node:assert/strict";
import { test } from "node:test";
import { createHandlers } from "./handlers.mjs";
import { dispatch } from "./dispatch.mjs";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createSmtpTransport } from "../transport/smtp.mjs";
import { startCaptureSmtp } from "../dev/captureSmtp.mjs";

async function seed() {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "me@mail.example.net", oidcSubject: "s" });
  const drafts = store.createMailbox(acct.id, { name: "Drafts", role: "drafts" });
  const sent = store.createMailbox(acct.id, { name: "Sent", role: "sent" });
  const identity = store.addIdentity(acct.id, { email: "me@mail.example.net", name: "Me" });
  return { store, accountId: acct.id, draftsId: drafts.id, sentId: sent.id, identityId: identity.id };
}

test("EmailSubmission/set sends the draft via SMTP and moves it Drafts->Sent", async () => {
  const sink = await startCaptureSmtp();
  try {
    const { store, accountId, draftsId, sentId, identityId } = await seed();
    const transport = createSmtpTransport({ host: sink.host, port: sink.port });
    const handlers = createHandlers(store, { transport });
    const ctx = { accountId };
    const call = (mc) => dispatch({ using: [], methodCalls: mc }, handlers, ctx);

    // Compose a draft.
    const draft = (await call([["Email/set", {
      create: { c: {
        mailboxIds: { [draftsId]: true },
        keywords: { $draft: true, $seen: true },
        from: [{ name: "Me", email: "me@mail.example.net" }],
        to: [{ email: "you@example.com" }],
        subject: "Hello from Bastionary Mail",
        textBody: [{ partId: "t", type: "text/plain" }],
        bodyValues: { t: { value: "First message sent by our own server." } },
      } },
    }, "c"]])).methodResponses[0][1];
    const emailId = draft.created.c.id;

    // Submit it, with onSuccessUpdateEmail moving Drafts->Sent + $seen.
    const sub = (await call([["EmailSubmission/set", {
      create: { s: { identityId, emailId, envelope: { mailFrom: { email: "me@mail.example.net" }, rcptTo: [{ email: "you@example.com" }] } } },
      onSuccessUpdateEmail: { "#s": { mailboxIds: { [sentId]: true }, keywords: { $seen: true } } },
    }, "s"]])).methodResponses[0][1];

    assert.ok(sub.created.s.id, "submission created");
    assert.equal(sub.created.s.deliveryStatus["you@example.com"].delivered, "yes");

    // The message actually reached the SMTP sink.
    assert.equal(sink.messages.length, 1);
    assert.equal(sink.messages[0].mailFrom, "me@mail.example.net");
    assert.deepEqual(sink.messages[0].rcptTo, ["you@example.com"]);
    assert.match(sink.messages[0].data, /\r\nSubject: Hello from Bastionary Mail\r\n/);

    // The email moved out of Drafts into Sent.
    const moved = store.getEmails(accountId, [emailId])[0];
    assert.deepEqual(moved.mailboxIds, [sentId]);
    assert.ok(!moved.mailboxIds.includes(draftsId));
  } finally {
    await sink.close();
  }
});

test("EmailSubmission/set cannot use a foreign identity or spoof the envelope/header sender", async () => {
  const sink = await startCaptureSmtp();
  try {
    const store = createMemoryStore();
    const alice = store.createAccount({ email: "alice@mail.example.net", oidcSubject: "alice" });
    const bob = store.createAccount({ email: "bob@mail.example.net", oidcSubject: "bob" });
    const drafts = store.createMailbox(alice.id, { name: "Drafts", role: "drafts" });
    const aliceIdentity = store.addIdentity(alice.id, { email: "alice@mail.example.net" });
    const bobIdentity = store.addIdentity(bob.id, { email: "bob@mail.example.net" });
    const foreignFrom = store.createEmail(alice.id, {
      mailboxIds: [drafts.id],
      from: [{ email: "bob@mail.example.net" }],
      to: [{ email: "victim@example.com" }],
      textBody: "spoof",
      receivedAt: 1,
    });
    const validFrom = store.createEmail(alice.id, {
      mailboxIds: [drafts.id],
      from: [{ email: "alice@mail.example.net" }],
      to: [{ email: "victim@example.com" }],
      textBody: "spoof envelope",
      receivedAt: 2,
    });
    const transport = createSmtpTransport({ host: sink.host, port: sink.port });
    const handlers = createHandlers(store, { transport });

    const response = await dispatch(
      {
        using: [],
        methodCalls: [["EmailSubmission/set", {
          create: {
            foreignIdentity: {
              identityId: bobIdentity.id,
              emailId: foreignFrom.id,
              envelope: { mailFrom: { email: "bob@mail.example.net" }, rcptTo: [{ email: "victim@example.com" }] },
            },
            spoofedEnvelope: {
              identityId: aliceIdentity.id,
              emailId: validFrom.id,
              envelope: { mailFrom: { email: "attacker@example.net" }, rcptTo: [{ email: "victim@example.com" }] },
            },
          },
        }, "s"]],
      },
      handlers,
      { accountId: alice.id },
    );
    const result = response.methodResponses[0][1];
    assert.equal(result.created, null);
    assert.equal(result.notCreated.foreignIdentity.type, "invalidProperties");
    assert.equal(result.notCreated.spoofedEnvelope.type, "invalidProperties");
    assert.equal(sink.messages.length, 0);
  } finally {
    await sink.close();
  }
});

test("EmailSubmission/set rejects a recipient carrying CRLF (SMTP command injection)", async () => {
  const sink = await startCaptureSmtp();
  try {
    const { store, accountId, draftsId, identityId } = await seed();
    const email = store.createEmail(accountId, {
      mailboxIds: [draftsId],
      from: [{ email: "me@mail.example.net" }],
      to: [{ email: "you@example.com" }],
      textBody: "x",
      receivedAt: 1,
    });
    const transport = createSmtpTransport({ host: sink.host, port: sink.port });
    const handlers = createHandlers(store, { transport });
    const response = await dispatch(
      { using: [], methodCalls: [["EmailSubmission/set", {
        create: { s: {
          identityId,
          emailId: email.id,
          envelope: {
            mailFrom: { email: "me@mail.example.net" },
            rcptTo: [{ email: "victim@example.com\r\nRCPT TO:<bcc@evil.tld>\r\nDATA\r\nInjected" }],
          },
        } },
      }, "s"]] },
      handlers,
      { accountId },
    );
    const result = response.methodResponses[0][1];
    assert.equal(result.created, null);
    assert.equal(result.notCreated.s.type, "invalidProperties");
    assert.ok(result.notCreated.s.properties.includes("envelope"));
    assert.equal(sink.messages.length, 0, "nothing should have been sent");
  } finally {
    await sink.close();
  }
});

test("EmailSubmission/set with no transport configured reports forbiddenToSend", async () => {
  const { store, accountId, draftsId } = await seed();
  const e = store.createEmail(accountId, { mailboxIds: [draftsId], from: [{ email: "me@mail.example.net" }], to: [{ email: "you@x" }], textBody: "x", receivedAt: 1 });
  const handlers = createHandlers(store); // no transport
  const res = (await dispatch({ using: [], methodCalls: [["EmailSubmission/set", {
    create: { s: { emailId: e.id, envelope: { mailFrom: { email: "me@mail.example.net" }, rcptTo: [{ email: "you@x" }] } } },
  }, "s"]] }, handlers, { accountId })).methodResponses[0][1];
  assert.equal(res.created, null);
  assert.equal(res.notCreated.s.type, "forbiddenToSend");
});

test("EmailSubmission/set holds a future-dated send (HOLDUNTIL) as queued, not sent", async () => {
  const sink = await startCaptureSmtp();
  try {
    const { store, accountId, draftsId, identityId } = await seed();
    const transport = createSmtpTransport({ host: sink.host, port: sink.port });
    const handlers = createHandlers(store, { transport, now: () => Date.parse("2026-07-06T00:00:00Z") });
    const e = store.createEmail(accountId, { mailboxIds: [draftsId], from: [{ email: "me@mail.example.net" }], to: [{ email: "you@x" }], textBody: "later", receivedAt: 1 });
    const future = "2026-07-06T12:00:00Z";
    const res = (await dispatch({ using: [], methodCalls: [["EmailSubmission/set", {
      create: { s: { identityId, emailId: e.id, envelope: { mailFrom: { email: "me@mail.example.net", parameters: { HOLDUNTIL: future } }, rcptTo: [{ email: "you@x" }] } } },
    }, "s"]] }, handlers, { accountId })).methodResponses[0][1];
    assert.equal(res.created.s.undoStatus, "pending");
    assert.equal(res.created.s.deliveryStatus["you@x"].delivered, "queued");
    assert.equal(sink.messages.length, 0); // held, not delivered now
  } finally {
    await sink.close();
  }
});
