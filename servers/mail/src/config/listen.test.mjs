import assert from "node:assert/strict";
import { test } from "node:test";
import { readListenConfig } from "./listen.mjs";

test("an empty env yields today's defaults", () => {
  const config = readListenConfig({});
  assert.deepEqual(config.http, { host: "0.0.0.0", port: 8080 });
  assert.equal(config.smtp.host, "0.0.0.0");
  assert.equal(config.smtp.enabled, false);
  assert.equal(config.sieve.host, "0.0.0.0");
  assert.equal(config.sieve.enabled, false);
});

test("MAILSERVER_PORT is used when PORT is unset", () => {
  assert.equal(readListenConfig({ MAILSERVER_PORT: "9000" }).http.port, 9000);
});

test("PORT wins over MAILSERVER_PORT", () => {
  const config = readListenConfig({ PORT: "3000", MAILSERVER_PORT: "9000" });
  assert.equal(config.http.port, 3000);
  assert.equal(config.http.host, "0.0.0.0");
});

test("smtp is enabled with port 2525 when MAILSERVER_SMTP_PORT is set", () => {
  const config = readListenConfig({ MAILSERVER_SMTP_PORT: "2525" });
  assert.deepEqual(config.smtp, { host: "0.0.0.0", port: 2525, enabled: true });
  assert.equal(config.sieve.enabled, false);
});

test("sieve is enabled only when MAILSERVER_SIEVE_PORT is set", () => {
  const config = readListenConfig({ MAILSERVER_SIEVE_PORT: "4190" });
  assert.deepEqual(config.sieve, { host: "0.0.0.0", port: 4190, enabled: true });
  assert.equal(config.smtp.enabled, false);
});

test("hosts can be overridden per listener", () => {
  const config = readListenConfig({
    MAILSERVER_SMTP_PORT: "2525",
    MAILSERVER_SMTP_HOST: "127.0.0.1",
    MAILSERVER_SIEVE_PORT: "4190",
    MAILSERVER_SIEVE_HOST: "10.0.0.5",
  });
  assert.equal(config.smtp.host, "127.0.0.1");
  assert.equal(config.sieve.host, "10.0.0.5");
  assert.equal(config.http.host, "0.0.0.0");
});

test("a port that is not an integer 1-65535 throws bad port <NAME>", () => {
  for (const value of ["abc", "0", "-1", "65536", "1.5", "80x"]) {
    assert.throws(
      () => readListenConfig({ PORT: value }),
      new Error("bad port PORT"),
      `PORT=${value}`,
    );
  }
  assert.throws(() => readListenConfig({ MAILSERVER_PORT: "abc" }), new Error("bad port MAILSERVER_PORT"));
  assert.throws(() => readListenConfig({ MAILSERVER_SMTP_PORT: "99999" }), new Error("bad port MAILSERVER_SMTP_PORT"));
  assert.throws(() => readListenConfig({ MAILSERVER_SIEVE_PORT: "0" }), new Error("bad port MAILSERVER_SIEVE_PORT"));
});

test("the boundary ports 1 and 65535 are accepted", () => {
  assert.equal(readListenConfig({ PORT: "1" }).http.port, 1);
  assert.equal(readListenConfig({ PORT: "65535" }).http.port, 65535);
});
