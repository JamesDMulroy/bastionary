import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import {createRequire} from "node:module";
const require = createRequire(import.meta.url);
const babel = require("@babel/core");

test("route error uses only a short opaque support reference and retains recovery", () => {
  const path = new URL("../src/app/error.tsx",import.meta.url);
  const code = babel.transformSync(fs.readFileSync(path,"utf8"),{
    filename:"error.tsx",configFile:false,babelrc:false,presets:["@babel/preset-typescript"],
    plugins:["@babel/plugin-transform-react-jsx","@babel/plugin-transform-modules-commonjs"],
  }).code;
  const module={exports:{}};
  const calls=[];
  const reset=()=>{};
  vm.runInNewContext(code,{module,exports:module.exports,require: id => {
    assert.equal(id,"react");
    return {useEffect: f=>f()};
  },React:{createElement:(type,props,...children)=>({type,props,children})},
    console:{error:(...args)=>calls.push(args)}});
  const component=module.exports.default;
  const result = component({error:{digest:"abc-123",message:"synthetic message"},reset});
  const serialized=JSON.stringify(result);
  assert.match(serialized,/Support Reference/);
  assert.match(serialized,/abc-123/);
  assert.match(serialized,/Try Again/);
  assert.match(serialized,/Reload Page/);
  assert.deepEqual(calls.pop(),["Bastionary Mail route failed; support reference:","abc-123"]);
  for (const digest of ["unknown invalid","a".repeat(65),undefined]) {
    assert.doesNotMatch(JSON.stringify(component({error:{digest,message:"synthetic hidden"},reset})),/Support Reference|synthetic hidden/);
    assert.deepEqual(calls.pop(),["Bastionary Mail route failed."]);
  }
});
