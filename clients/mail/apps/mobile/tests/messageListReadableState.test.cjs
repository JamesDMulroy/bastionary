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

test("message rows expose selection and text unread states without including private previews in the label", () => {
  const {MessageList} = load("components/MessageList.tsx");
  let picked;
  let archived;
  const seen = {id:"1", keywords:{$seen:true},subject:"Seen",preview:"Private mock preview", receivedAt:null};
  const fresh = {...seen,id:"2",keywords:{},subject:"Fresh"};
  const display = MessageList({mailboxId:"inbox",mailboxes:[{id:"inbox",name:"Inbox"}],
    messages:[seen,fresh], total:2,selectedEmailId:"1", onSelect: v=>picked=v, onArchive: v=>archived=v});
  const [list] = elements(display,"FlatList");
  assert.equal(list.props.keyExtractor(fresh),"2");
  const first = list.props.renderItem({item:seen});
  const second = list.props.renderItem({item:fresh});
  const [selected] = elements(first,"Pressable");
  const [unread] = elements(second,"Pressable");
  assert.equal(selected.props.accessibilityState.selected,true);
  assert.match(selected.props.accessibilityLabel,/, Read$/);
  assert.doesNotMatch(selected.props.accessibilityLabel,/Private mock preview/);
  assert.equal(unread.props.accessibilityState.selected,false);
  assert.match(unread.props.accessibilityLabel,/, Unread$/);
  assert.ok(elements(unread,"Text").some(node=>node.children[0] === "Unread"));
  unread.props.onPress();
  second.props.onArchive();
  assert.equal(picked, fresh);
  assert.equal(archived, fresh);
});
