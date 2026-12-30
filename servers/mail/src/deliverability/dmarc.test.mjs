import assert from "node:assert/strict";
import { test } from "node:test";
import { evaluateDmarc, parseDmarcRecord } from "./dmarc.mjs";

function resolver(records) {
  const calls = [];
  return {
    calls,
    async resolveTxt(name) {
      calls.push(name);
      const answer = records[name];
      if (answer == null) throw Object.assign(new Error("not found"), { code: "ENODATA" });
      return answer.map((record) => [record]);
    },
  };
}

test("DMARC passes when SPF is aligned and authenticated", async () => {
  const dns = resolver({ "_dmarc.author.example": ["v=DMARC1; p=reject; aspf=s; adkim=s"] });
  const result = await evaluateDmarc({
    fromDomain: "author.example",
    spf: { result: "pass", domain: "author.example" },
    dkim: { result: "none", signatures: [] },
    resolver: dns,
  });

  assert.equal(result.result, "pass");
  assert.equal(result.spfAligned, true);
  assert.equal(result.disposition, "none");
});

test("DMARC fails with reject action when passing SPF and DKIM are misaligned", async () => {
  const dns = resolver({ "_dmarc.author.example": ["v=DMARC1; p=reject; aspf=s; adkim=s"] });
  const result = await evaluateDmarc({
    fromDomain: "author.example",
    spf: { result: "pass", domain: "envelope.other.example" },
    dkim: {
      result: "pass",
      signatures: [{ result: "pass", domain: "signer.other.example", selector: "mail" }],
    },
    resolver: dns,
  });

  assert.equal(result.result, "fail");
  assert.equal(result.spfAligned, false);
  assert.equal(result.dkimAligned, false);
  assert.equal(result.policy, "reject");
  assert.equal(result.disposition, "reject");
});

test("DMARC relaxed alignment uses the public suffix list and accepts a sibling subdomain", async () => {
  const dns = resolver({ "_dmarc.mail.example.co.uk": ["v=DMARC1; p=quarantine"] });
  const result = await evaluateDmarc({
    fromDomain: "mail.example.co.uk",
    spf: { result: "fail", domain: "unrelated.example" },
    dkim: {
      result: "pass",
      signatures: [{ result: "pass", domain: "signing.example.co.uk", selector: "mail" }],
    },
    resolver: dns,
  });

  assert.equal(result.result, "pass");
  assert.equal(result.dkimAligned, true);
});

test("DMARC falls back to the organizational domain and applies sp to subdomains", async () => {
  const dns = resolver({ "_dmarc.example.com": ["v=DMARC1; p=reject; sp=quarantine"] });
  const result = await evaluateDmarc({
    fromDomain: "mail.example.com",
    spf: { result: "fail", domain: "mail.example.com" },
    dkim: { result: "none", signatures: [] },
    resolver: dns,
  });

  assert.deepEqual(dns.calls, ["_dmarc.mail.example.com", "_dmarc.example.com"]);
  assert.equal(result.result, "fail");
  assert.equal(result.policyDomain, "example.com");
  assert.equal(result.policy, "quarantine");
  assert.equal(result.disposition, "quarantine");
});

test("DMARC rejects malformed or duplicate policy tags", () => {
  assert.throws(() => parseDmarcRecord("p=reject; v=DMARC1"), /version/);
  assert.throws(() => parseDmarcRecord("v=DMARC1; p=reject; p=none"), /duplicate/);
  assert.throws(() => parseDmarcRecord("v=DMARC1; p=discard"), /policy/);
});
