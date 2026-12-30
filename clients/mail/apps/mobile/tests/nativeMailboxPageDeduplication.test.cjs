const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const babel = require("@babel/core");
const createElement = (type, props, ...children) => ({type, props: props ?? {}, children});
function load(file, extra = "", runtime = {}) {
  const filename = path.join(__dirname, "../src", file);
  const native = new Proxy({StyleSheet:{create: (styles) => styles}}, {get: (target,key) => target[key] ?? key});
  const module = {exports:{}};
  const code = babel.transformSync(fs.readFileSync(filename, "utf8") + "\n" + extra, {
    filename, configFile:false, babelrc:false, presets:["@babel/preset-typescript"],
    plugins:["@babel/plugin-transform-react-jsx", "@babel/plugin-transform-modules-commonjs"],
  }).code;
  vm.runInNewContext(code, {module,exports:module.exports, React:{createElement}, ...runtime,
    require: (id) => id === "react-native" ? native
      : id === "./SwipeRow" ? {SwipeRow:"SwipeRow"}
      : id === "react" || id === "expo-router" || id.startsWith("@/") ? {}
      : (() => { throw Error("Unexpected dependency: " + id); })()});
  return module.exports;
}
function elements(value, type) {
  if (Array.isArray(value)) return value.flatMap((child) => elements(child, type));
  if (!value || typeof value !== "object") return [];
  return (value.type === type ? [value] : []).concat(elements(value.children, type));
}

test("pages merge once, in stable order, with independent account/mailbox boundaries", () => {
  const file = "app/(mail)/[mailboxId]/index.tsx";
  const raw = fs.readFileSync(path.join(__dirname,"../src",file),"utf8");
  const legacy = raw.match(/messages: (\[\.\.\.current\.messages, \.\.\.next\.messages\])/);
  const {mergeMailboxPage} = load(file, legacy
    ? "module.exports.mergeMailboxPage = (current, request, next) => ({messages:" + legacy[1] + "});"
    : "module.exports.mergeMailboxPage = mergeMailboxPage;");
  const initial = {accountId:"A",mailboxId:"inbox",messages:[{id:"1"},{id:"2",kind:"first"}],nextPosition:2,total:3};
  const next = {...initial,messages:[{id:"2",kind:"repeat"},{id:"3"},{id:"3"}],nextPosition:4,total:4};
  const combined = mergeMailboxPage(initial,initial,next);
  assert.equal(Array.from(combined.messages, x=>x.id).join(","),"1,2,3");
  assert.equal(combined.messages[1].kind,"first");
  assert.equal(combined.nextPosition,4);
  assert.equal(combined.total,4);
  assert.equal(mergeMailboxPage(initial,initial,{...next,nextPosition:2}).nextPosition,null);
  assert.equal(mergeMailboxPage(initial,initial,{...next,accountId:"B"}),initial);
  assert.equal(mergeMailboxPage(initial,initial,{...next,mailboxId:"elsewhere"}),initial);
  assert.equal(mergeMailboxPage(combined,initial,next),combined);
  assert.equal(mergeMailboxPage(null,initial,next),null);
});
