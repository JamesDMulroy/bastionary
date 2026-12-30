import test from "node:test";
import assert from "node:assert/strict";
import { parseCidr, ipInCidr, matchesAny } from "./cidr.mjs";

test("10.0.0.0/8 contains 10.200.1.1 and not 11.0.0.1", () => {
  assert.equal(ipInCidr("10.200.1.1", "10.0.0.0/8"), true);
  assert.equal(ipInCidr("11.0.0.1", "10.0.0.0/8"), false);
});

test("a bare address matches only itself", () => {
  assert.equal(ipInCidr("192.168.1.5", "192.168.1.5"), true);
  assert.equal(ipInCidr("192.168.1.6", "192.168.1.5"), false);
  assert.equal(parseCidr("192.168.1.5").prefix, 32);
});

test("2001:db8::/32 contains 2001:db8:1::1", () => {
  assert.equal(ipInCidr("2001:db8:1::1", "2001:db8::/32"), true);
  assert.equal(ipInCidr("2001:db9::1", "2001:db8::/32"), false);
  assert.equal(parseCidr("2001:db8::/32").family, 6);
});

test("IPv4-mapped IPv6 matches as IPv4", () => {
  assert.equal(ipInCidr("::ffff:10.1.2.3", "10.0.0.0/8"), true);
  assert.equal(ipInCidr("::ffff:11.1.2.3", "10.0.0.0/8"), false);
});

test("1.2.3.4/33 parses to null", () => {
  assert.equal(parseCidr("1.2.3.4/33"), null);
});

test("invalid input yields null or false without throwing", () => {
  assert.equal(parseCidr("not-an-ip"), null);
  assert.equal(parseCidr(undefined), null);
  assert.equal(ipInCidr("garbage", "10.0.0.0/8"), false);
  assert.equal(ipInCidr("10.0.0.1", "garbage"), false);
});

test("matchesAny with an empty list is false", () => {
  assert.equal(matchesAny("10.0.0.1", []), false);
  assert.equal(matchesAny("10.0.0.1", ["192.168.0.0/16", "10.0.0.0/8"]), true);
});
