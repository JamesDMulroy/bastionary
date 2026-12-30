import test from "node:test";
import assert from "node:assert/strict";
import { parseContentLines } from "./icsLines.mjs";

test("unfolds a folded DESCRIPTION (CRLF + space)", () => {
  const text = "DESCRIPTION:Hello \r\n world\r\n";
  assert.deepEqual(parseContentLines(text), [
    { name: "DESCRIPTION", params: {}, value: "Hello world" },
  ]);
});

test("unfolds with LF + tab", () => {
  const text = "DESCRIPTION:Line one\n\t continues\nSUMMARY:Next\n";
  assert.deepEqual(parseContentLines(text), [
    { name: "DESCRIPTION", params: {}, value: "Line one continues" },
    { name: "SUMMARY", params: {}, value: "Next" },
  ]);
});

test("quoted CN keeps its comma and loses the quotes", () => {
  const [line] = parseContentLines(
    'ATTENDEE;PARTSTAT=ACCEPTED;CN="Bob, B":mailto:bob@example.com',
  );
  assert.equal(line.name, "ATTENDEE");
  assert.deepEqual(line.params, { PARTSTAT: "ACCEPTED", CN: "Bob, B" });
  assert.equal(line.value, "mailto:bob@example.com");
});

test("upper-cases name and param keys", () => {
  const [line] = parseContentLines("attendee;partstat=ACCEPTED:mailto:a@example.com");
  assert.equal(line.name, "ATTENDEE");
  assert.deepEqual(Object.keys(line.params), ["PARTSTAT"]);
});

test("BEGIN:VEVENT has no params", () => {
  assert.deepEqual(parseContentLines("BEGIN:VEVENT\r\n"), [
    { name: "BEGIN", params: {}, value: "VEVENT" },
  ]);
});

test("unescapes \\n, \\,, \\; and \\\\ in values", () => {
  const [line] = parseContentLines("DESCRIPTION:a\\nb\\, c\\; d\\\\e");
  assert.equal(line.value, "a\nb, c; d\\e");
});

test("skips lines without a colon", () => {
  assert.deepEqual(parseContentLines("garbage line\r\nSUMMARY:Hi\r\n"), [
    { name: "SUMMARY", params: {}, value: "Hi" },
  ]);
});

test("empty input returns []", () => {
  assert.deepEqual(parseContentLines(""), []);
});
