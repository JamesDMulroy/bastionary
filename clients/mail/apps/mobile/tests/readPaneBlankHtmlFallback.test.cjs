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

test("blank converted HTML falls through without replacing valid rich or plain text", () => {
  const {resolveBodyText} = load("components/ReadPane.tsx", "module.exports.resolveBodyText = resolveBodyText;");
  const payload = (html, plain, preview = "Preview") => ({
    htmlBody:[{partId:"r"}], textBody:[{partId:"p"}], preview,
    bodyValues:{r:{value:html},p:{value:plain}},
  });
  assert.equal(resolveBodyText(payload("<p>Rich &amp; text</p>","Plain")),"Rich & text");
  assert.equal(resolveBodyText(null),"");
  const later = payload("<span> </span>","Plain");
  later.htmlBody.push({partId:"later"});
  later.bodyValues.later = {value:"<p>Later rich</p>"};
  assert.equal(resolveBodyText(later),"Later rich");
  assert.equal(resolveBodyText(payload("<p>&nbsp;</p>"," Plain text "))," Plain text ");
  assert.equal(resolveBodyText(payload("<span> </span>","  ")),"Preview");
  assert.equal(resolveBodyText(payload("<span> </span>","","")),"");
});
