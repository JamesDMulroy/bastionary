import assert from "node:assert/strict";
import { test } from "node:test";
import { evaluateSieve, globMatch, jmapKeywordForFlag, parseSieve } from "./sieve.mjs";

// Default message mirrors the parseMime() output shape deliver.mjs passes in.
function msg(overrides = {}) {
  return {
    from: [{ name: "Boss", email: "boss@corp.com" }],
    to: [{ name: "Alice", email: "alice@mail.example.net" }],
    cc: null,
    subject: "Weekly report",
    textBody: "hello",
    size: 1000,
    header: (n) => (n === "x-priority" ? "1" : null),
    ...overrides,
  };
}

// The exact dialect apps/web ruleToSieve generates (match-type AFTER the header name).
const VIP_SCRIPT = [
  "# Bastionary rule: VIP (priority 1)",
  'require ["fileinto", "imap4flags"];',
  'if allof(address :all "From" :contains "boss@corp.com", header "Subject" :is "Weekly report") {',
  '  fileinto "mb-vip";',
  '  addflag "\\\\Seen";',
  "  stop;",
  "}",
].join("\n");

test("parseSieve parses the generator dialect into one allof block", () => {
  const blocks = parseSieve(VIP_SCRIPT);
  assert.equal(blocks.length, 1);
  const { test: cond, actions } = blocks[0];
  assert.equal(cond.type, "allof");
  assert.equal(cond.tests.length, 2);
  assert.deepEqual(cond.tests[0], {
    type: "address",
    headerName: "From",
    matchType: "contains",
    value: "boss@corp.com",
  });
  assert.deepEqual(cond.tests[1], {
    type: "header",
    headerName: "Subject",
    matchType: "is",
    value: "Weekly report",
  });
  assert.deepEqual(actions, [
    { kind: "fileinto", mailboxId: "mb-vip" },
    { kind: "addflag", flag: "\\Seen" },
    { kind: "stop" },
  ]);
});

test("evaluateSieve applies fileinto + flag on a matching message", () => {
  const r = evaluateSieve(VIP_SCRIPT, msg());
  assert.equal(r.matched, true);
  assert.deepEqual(r.fileinto, ["mb-vip"]);
  assert.deepEqual(r.addKeywords, ["$seen"]);
  assert.equal(r.discard, false);
});

test("evaluateSieve does not match a different sender", () => {
  const r = evaluateSieve(VIP_SCRIPT, msg({ from: [{ name: "Eve", email: "eve@other.com" }] }));
  assert.equal(r.matched, false);
  assert.deepEqual(r.fileinto, []);
});

test("anyof matches when one branch matches", () => {
  const s = 'if anyof(header "Subject" :contains "zzz", header "Subject" :contains "Weekly") { fileinto "mb-1"; }';
  assert.deepEqual(evaluateSieve(s, msg()).fileinto, ["mb-1"]);
});

test("not inverts a test", () => {
  const s = 'if not header "Subject" :contains "zzz" { fileinto "mb-1"; }';
  assert.equal(evaluateSieve(s, msg()).matched, true);
});

test("discard action discards", () => {
  const s = 'require ["fileinto"];\nif header "Subject" :contains "lottery" { discard; }';
  const r = evaluateSieve(s, msg({ subject: "You won the lottery" }));
  assert.equal(r.discard, true);
});

test("stop halts processing of later blocks", () => {
  const s = [
    'if header "Subject" :contains "Weekly" { fileinto "mb-first"; stop; }',
    'if header "Subject" :contains "report" { fileinto "mb-second"; }',
  ].join("\n");
  const r = evaluateSieve(s, msg());
  assert.deepEqual(r.fileinto, ["mb-first"]);
});

test(":matches implements globs", () => {
  assert.equal(evaluateSieve('if header "Subject" :matches "Weekly*" { stop; }', msg()).matched, true);
  assert.equal(evaluateSieve('if header "Subject" :matches "*report" { stop; }', msg()).matched, true);
  assert.equal(evaluateSieve('if header "Subject" :matches "Daily*" { stop; }', msg()).matched, false);
});

test("size :over compares raw size", () => {
  assert.equal(evaluateSieve('if size :over 500 { stop; }', msg()).matched, true);
  assert.equal(evaluateSieve('if size :over 5000 { stop; }', msg()).matched, false);
  // Generator quirk: size emitted with a match-type tag + quoted number.
  assert.equal(evaluateSieve('if size :over :contains "500" { stop; }', msg()).matched, true);
});

test("arbitrary headers resolve through message.header()", () => {
  const r = evaluateSieve('if header "X-Priority" :is "1" { setflag "$urgent"; }', msg());
  assert.deepEqual(r.addKeywords, ["$urgent"]);
});

test("standard RFC argument order also parses", () => {
  const s = 'if address :all :contains "From" "boss@corp.com" { fileinto "mb-vip"; }';
  assert.deepEqual(evaluateSieve(s, msg()).fileinto, ["mb-vip"]);
});

test("redirect addresses are collected, never auto-sent here", () => {
  const r = evaluateSieve('if true { redirect "a@b.com"; }', msg());
  assert.deepEqual(r.redirects, ["a@b.com"]);
});

test("removeflag lands in removeKeywords", () => {
  const r = evaluateSieve('if true { removeflag "\\\\Flagged"; }', msg());
  assert.deepEqual(r.removeKeywords, ["$flagged"]);
});

test("malformed scripts throw from parseSieve", () => {
  assert.throws(() => parseSieve("if header { }"));
  assert.throws(() => parseSieve('if header "Subject" :contains "x" { fileinto'));
  assert.throws(() => parseSieve("frobnicate;"));
});

test("hostile values stay data (escaping round-trip)", () => {
  // The generator escapes `"` in values; the parser must un-escape and treat
  // the whole thing as a single string, not new Sieve syntax.
  const s = 'if header "Subject" :contains "x\\" { discard; } if true { fileinto \\"y" { fileinto "mb-1"; }';
  const blocks = parseSieve(s);
  assert.equal(blocks.length, 1);
  assert.equal(blocks[0].test.value, 'x" { discard; } if true { fileinto "y');
});

test("jmapKeywordForFlag maps IMAP system flags to JMAP keywords", () => {
  assert.equal(jmapKeywordForFlag("\\Seen"), "$seen");
  assert.equal(jmapKeywordForFlag("\\\\Seen"), "$seen");
  assert.equal(jmapKeywordForFlag("\\Flagged"), "$flagged");
  assert.equal(jmapKeywordForFlag("$custom"), "$custom");
  assert.equal(jmapKeywordForFlag("other"), "other");
});

test("evaluateSieve never throws on a weird message shape", () => {
  const r = evaluateSieve(VIP_SCRIPT, { header: null, from: "not-an-array" });
  assert.equal(r.matched, false);
});

test("globMatch handles * and ? and treats everything else literally", () => {
  assert.equal(globMatch("invoice-42.pdf", "invoice-*.pdf"), true);
  assert.equal(globMatch("abc", "a?c"), true);
  assert.equal(globMatch("ac", "a?c"), false);
  assert.equal(globMatch("a.c", "a.c"), true);
  assert.equal(globMatch("abc", "a.c"), false);
  assert.equal(globMatch("", "*"), true);
  assert.equal(globMatch("x", ""), false);
  assert.equal(globMatch("(re)[g]", "(re)[g]"), true);
  assert.equal(globMatch("*xb", "*b"), true);
  assert.equal(globMatch("a*b", "a*b"), true);
  assert.equal(globMatch("ab", "a**b"), true);
});

test("globMatch stays fast on a pattern that would make a regex backtrack", () => {
  const text = "a".repeat(5000);
  const pattern = "*a".repeat(20) + "*b";
  const started = Date.now();
  assert.equal(globMatch(text, pattern), false);
  assert.ok(Date.now() - started < 1000);
});
