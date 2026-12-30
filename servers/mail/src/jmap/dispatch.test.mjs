import assert from "node:assert/strict";
import { test } from "node:test";
import { dispatch, jmapError } from "./dispatch.mjs";

test("dispatches a call to its handler and echoes the callId", async () => {
  const handlers = { "Core/echo": async (args) => args };
  const res = await dispatch(
    { methodCalls: [["Core/echo", { hi: 1 }, "c0"]] },
    handlers,
  );
  assert.deepEqual(res.methodResponses, [["Core/echo", { hi: 1 }, "c0"]]);
});

test("unknown method → error/unknownMethod (batch continues)", async () => {
  const res = await dispatch(
    { methodCalls: [["Nope/get", {}, "c1"], ["Core/echo", { a: 1 }, "c2"]] },
    { "Core/echo": async (a) => a },
  );
  assert.deepEqual(res.methodResponses[0], ["error", { type: "unknownMethod" }, "c1"]);
  assert.deepEqual(res.methodResponses[1], ["Core/echo", { a: 1 }, "c2"]);
});

test("handler throwing a typed jmapError surfaces that type", async () => {
  const handlers = { "Email/set": async () => { throw jmapError("stateMismatch"); } };
  const res = await dispatch({ methodCalls: [["Email/set", {}, "c1"]] }, handlers);
  assert.deepEqual(res.methodResponses[0], ["error", { type: "stateMismatch" }, "c1"]);
});

test("handler throwing a plain error → serverFail", async () => {
  const handlers = { "Email/get": async () => { throw new Error("boom"); } };
  const res = await dispatch({ methodCalls: [["Email/get", {}, "c1"]] }, handlers);
  assert.deepEqual(res.methodResponses[0], ["error", { type: "serverFail" }, "c1"]);
});

test("back-reference: /ids from a prior query feeds the next call", async () => {
  const handlers = {
    "Email/query": async () => ({ ids: ["e1", "e2"] }),
    "Email/get": async (args) => ({ got: args.ids }),
  };
  const res = await dispatch(
    {
      methodCalls: [
        ["Email/query", { filter: {} }, "q"],
        ["Email/get", { "#ids": { resultOf: "q", name: "Email/query", path: "/ids" } }, "g"],
      ],
    },
    handlers,
  );
  assert.deepEqual(res.methodResponses[1], ["Email/get", { got: ["e1", "e2"] }, "g"]);
});

test("back-reference wildcard /list/*/id maps over an array", async () => {
  const handlers = {
    "Email/get": async () => ({ list: [{ id: "a" }, { id: "b" }] }),
    "Thread/get": async (args) => ({ ids: args.ids }),
  };
  const res = await dispatch(
    {
      methodCalls: [
        ["Email/get", {}, "e"],
        ["Thread/get", { "#ids": { resultOf: "e", name: "Email/get", path: "/list/*/id" } }, "t"],
      ],
    },
    handlers,
  );
  assert.deepEqual(res.methodResponses[1], ["Thread/get", { ids: ["a", "b"] }, "t"]);
});

test("bad back-reference (wrong resultOf) → invalidResultReference", async () => {
  const res = await dispatch(
    { methodCalls: [["Email/get", { "#ids": { resultOf: "nope", name: "X", path: "/ids" } }, "g"]] },
    { "Email/get": async (a) => a },
  );
  assert.deepEqual(res.methodResponses[0], ["error", { type: "invalidResultReference" }, "g"]);
});

test("malformed call shape → invalidArguments, batch survives", async () => {
  const res = await dispatch({ methodCalls: [["only-two", {}]] }, {});
  assert.equal(res.methodResponses[0][0], "error");
  assert.equal(res.methodResponses[0][1].type, "invalidArguments");
});

test("no methodCalls → empty responses", async () => {
  const res = await dispatch({}, {});
  assert.deepEqual(res.methodResponses, []);
});
