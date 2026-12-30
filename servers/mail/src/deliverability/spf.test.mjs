import assert from "node:assert/strict";
import { test } from "node:test";
import { evaluateSpf } from "./spf.mjs";

function dns(records) {
  const calls = [];
  const resolver = {
    calls,
    async resolveTxt(name) {
      calls.push(["TXT", name]);
      const value = records.TXT?.[name];
      if (value == null) throw Object.assign(new Error("not found"), { code: "ENODATA" });
      return value.map((entry) => [entry]);
    },
    async resolve4(name) {
      calls.push(["A", name]);
      const value = records.A?.[name];
      if (value == null) throw Object.assign(new Error("not found"), { code: "ENODATA" });
      return value;
    },
    async resolve6(name) {
      calls.push(["AAAA", name]);
      const value = records.AAAA?.[name];
      if (value == null) throw Object.assign(new Error("not found"), { code: "ENODATA" });
      return value;
    },
    async resolveMx(name) {
      calls.push(["MX", name]);
      const value = records.MX?.[name];
      if (value == null) throw Object.assign(new Error("not found"), { code: "ENODATA" });
      return value.map((exchange, priority) => ({ exchange, priority }));
    },
    async reverse(ip) {
      calls.push(["PTR", ip]);
      const value = records.PTR?.[ip];
      if (value == null) throw Object.assign(new Error("not found"), { code: "ENODATA" });
      return value;
    },
  };
  return resolver;
}

test("SPF returns pass for an authorized IPv4 sender and fail for the wrong IP", async () => {
  const resolver = dns({ TXT: { "sender.example": ["v=spf1 ip4:192.0.2.0/24 -all"] } });

  const pass = await evaluateSpf({
    ip: "192.0.2.42",
    mailFrom: "bounce@sender.example",
    helo: "mx.sender.example",
    resolver,
  });
  const fail = await evaluateSpf({
    ip: "198.51.100.7",
    mailFrom: "bounce@sender.example",
    helo: "mx.sender.example",
    resolver,
  });

  assert.equal(pass.result, "pass");
  assert.equal(pass.domain, "sender.example");
  assert.equal(pass.mechanism, "ip4:192.0.2.0/24");
  assert.equal(fail.result, "fail");
  assert.equal(fail.mechanism, "-all");
});

test("SPF evaluates include, a, mx, and redirect while retaining the MAIL FROM identity", async () => {
  const resolver = dns({
    TXT: {
      "sender.example": ["v=spf1 include:include.example redirect=redirect.example"],
      "include.example": ["v=spf1 a -all"],
      "redirect.example": ["v=spf1 mx -all"],
    },
    MX: { "redirect.example": ["mx.redirect.example"] },
    A: { "include.example": ["192.0.2.10"], "mx.redirect.example": ["198.51.100.20"] },
  });

  const included = await evaluateSpf({ ip: "192.0.2.10", mailFrom: "sender@sender.example", helo: "helo.example", resolver });
  const redirected = await evaluateSpf({ ip: "198.51.100.20", mailFrom: "sender@sender.example", helo: "helo.example", resolver });

  assert.equal(included.result, "pass");
  assert.equal(redirected.result, "pass");
  assert.equal(redirected.domain, "sender.example", "redirect never changes the authenticated MAIL FROM domain");
});

test("SPF returns softfail, neutral, none, and permerror without network fallbacks", async () => {
  const soft = await evaluateSpf({
    ip: "203.0.113.4",
    mailFrom: "sender@soft.example",
    helo: "helo.example",
    resolver: dns({ TXT: { "soft.example": ["v=spf1 ~all"] } }),
  });
  const neutral = await evaluateSpf({
    ip: "203.0.113.4",
    mailFrom: "sender@neutral.example",
    helo: "helo.example",
    resolver: dns({ TXT: { "neutral.example": ["v=spf1 ?all"] } }),
  });
  const none = await evaluateSpf({
    ip: "203.0.113.4",
    mailFrom: "sender@none.example",
    helo: "helo.example",
    resolver: dns({ TXT: { "none.example": ["unrelated=record"] } }),
  });
  const multiple = await evaluateSpf({
    ip: "203.0.113.4",
    mailFrom: "sender@multiple.example",
    helo: "helo.example",
    resolver: dns({ TXT: { "multiple.example": ["v=spf1 -all", "v=spf1 +all"] } }),
  });

  assert.equal(soft.result, "softfail");
  assert.equal(neutral.result, "neutral");
  assert.equal(none.result, "none");
  assert.equal(multiple.result, "permerror");
});

test("SPF enforces the ten-term DNS lookup limit", async () => {
  const includes = Array.from({ length: 11 }, (_unused, index) => `include:i${index}.example`).join(" ");
  const txt = { "sender.example": [`v=spf1 ${includes} -all`] };
  for (let index = 0; index < 11; index++) txt[`i${index}.example`] = ["v=spf1 -all"];

  const result = await evaluateSpf({
    ip: "203.0.113.4",
    mailFrom: "sender@sender.example",
    helo: "helo.example",
    resolver: dns({ TXT: txt }),
  });
  assert.equal(result.result, "permerror");
  assert.match(result.reason, /lookup limit/);
});
