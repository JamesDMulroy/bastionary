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

test("both folder rails distinguish genuine zero unread from total and expose selection", () => {
  const {FolderRail} = load("components/FolderRail.tsx");
  const inbox = {name:"Inbox", id:"inbox", unreadEmails:0,totalEmails:9};
  const journal = {name:"Journal",id:"journal",unreadEmails:3,totalEmails:5};
  for (const compact of [false,true]) {
    let chosen;
    const tree = FolderRail({mailboxes:[inbox,journal],selectedMailboxId:"inbox",onSelect:v=>chosen=v,compact});
    const [first,second] = elements(tree,"Pressable");
    assert.equal(first.props.accessibilityLabel,"Inbox, Unread: 0");
    assert.equal(first.props.accessibilityState.selected,true);
    assert.equal(second.props.accessibilityLabel,"Journal, Unread: 3");
    assert.equal(second.props.accessibilityState.selected,false);
    assert.match(JSON.stringify(first.children),/Unread: 0/);
    assert.doesNotMatch(JSON.stringify(first.children),/Unread: 9/);
    second.props.onPress();
    assert.equal(chosen,journal);
  }
});
