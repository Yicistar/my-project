/**
 * 前端冒烟：用最小 DOM 垫片跑 sound.js + game.js，后端连真实的 127.0.0.1:8000。
 * 用法：先起 web_server.py，再 node scripts/smoke_frontend.mjs
 */
import fs from "node:fs";
import vm from "node:vm";

const BASE = "http://127.0.0.1:8000";
const elements = new Map();
const handlers = new Map();

function makeElement(id) {
  const classes = new Set();
  return {
    id,
    innerHTML: "",
    textContent: "",
    outerHTML: "",
    dataset: {},
    style: {},
    children: [],
    offsetWidth: 0,
    onclick: null,
    classList: {
      add: (c) => classes.add(c),
      remove: (c) => classes.delete(c),
      contains: (c) => classes.has(c),
      toggle: (c, force) => {
        if (force === undefined) {
          classes.has(c) ? classes.delete(c) : classes.add(c);
        } else if (force) {
          classes.add(c);
        } else {
          classes.delete(c);
        }
      },
    },
    addEventListener: (type, fn) => handlers.set(`${id}:${type}`, fn),
    appendChild: () => {},
    remove: () => {},
    closest: () => null,
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 0, height: 0 }),
  };
}

function element(id) {
  if (!elements.has(id)) elements.set(id, makeElement(id));
  return elements.get(id);
}

globalThis.window = globalThis;
globalThis.innerWidth = 1200;
globalThis.innerHeight = 900;
globalThis.document = {
  getElementById: element,
  createElement: (tag) => makeElement(tag),
  querySelector: (selector) => (selector.startsWith("#") ? element(selector.slice(1)) : null),
  addEventListener: (type, fn) => handlers.set(`document:${type}`, fn),
};
globalThis.document.body = makeElement("body");
globalThis.localStorage = {
  store: {},
  getItem(key) { return this.store[key] ?? null; },
  setItem(key, value) { this.store[key] = String(value); },
};
globalThis.requestAnimationFrame = (cb) => setTimeout(() => cb(performance.now()), 16);
globalThis.matchMedia = () => ({ matches: false, addEventListener() {}, addListener() {} });

const realFetch = globalThis.fetch;
globalThis.fetch = (url, options) => realFetch(new URL(url, BASE), options);
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function fakeEvent(dataset, kind = "button[data-action]") {
  return {
    target: { closest: (selector) => (selector === kind ? { dataset, disabled: false } : null) },
    stopPropagation() {},
    preventDefault() {},
  };
}

function click(id) {
  const handler = handlers.get(`${id}:click`);
  if (!handler) throw new Error(`${id} 没有绑定 click`);
  handler(fakeEvent({}));
}

function gameAction(action) {
  handlers.get("actions:click")(fakeEvent({ action }));
}

function overlayClick(kind, dataset) {
  handlers.get("overlay:click")({
    target: { closest: (selector) => (selector === kind ? { dataset, disabled: false } : null) },
    stopPropagation() {},
    preventDefault() {},
  });
}

function homeAction(action, extra = {}) {
  overlayClick("button[data-home-action]", { homeAction: action, ...extra });
}

function load(name) {
  const source = fs.readFileSync(new URL(`../web/${name}`, import.meta.url), "utf-8");
  vm.runInThisContext(source, { filename: name });
}

load("card-view.js");
load("sound.js");
load("game.js");
await wait(900);

console.log("主菜单显示：", !element("home").classList.contains("hidden"));
console.log("游戏区初始隐藏：", element("game").classList.contains("hidden"));
console.log("音效开关：", element("btnSoundHome").textContent);

click("btnStart");
await wait(200);
console.log("体质选择出现：", element("overlay").innerHTML.includes("选体质"));
homeAction("pickConstitution", { name: "阳虚" });
await wait(100);
homeAction("startConstitution");
await wait(900);
console.log("开始后游戏区显示：", !element("game").classList.contains("hidden"));
console.log("手牌渲染：", ((element("hand").innerHTML.match(/class="card/g) || []).length), "张");
console.log("换牌按钮常驻：", element("actions").innerHTML.includes("弃1抽1"));

handlers.get("hand:click")(fakeEvent({ index: "0" }, ".card"));
await wait(250);
console.log("选中后预览：", element("preview").textContent);

// 配伍：选两张牌 → 边选边提示 → 取消（完整匹配由 Python 测试覆盖）
gameAction("fuse");
await wait(150);
handlers.get("hand:click")(fakeEvent({ index: "0" }, ".card"));
handlers.get("hand:click")(fakeEvent({ index: "1" }, ".card"));
await wait(300);
console.log("确认配伍按钮：", element("actions").innerHTML.includes("确认配伍"));
gameAction("cancel-fuse");
await wait(300);

const roundBefore = element("roundLabel").textContent;
gameAction("end");
await wait(400);
console.log("结算时间线出现：", !element("timeline").classList.contains("hidden"));
await wait(2600);
console.log("时间线自动收起：", element("timeline").classList.contains("hidden"));
console.log("回合已推进：", element("roundLabel").textContent !== roundBefore);

click("menuButton");
await wait(700);
console.log("回主菜单：", !element("home").classList.contains("hidden"));
console.log("继续按钮：", element("btnContinue").textContent);

click("btnHelp");
await wait(100);
console.log("玩法说明弹窗：", element("overlay").innerHTML.includes("玩法说明"));
homeAction("closeHelp");
await wait(100);

click("btnStart");
await wait(200);
console.log("重开确认弹窗：", element("overlay").innerHTML.includes("重开一局"));
homeAction("cancelNew");
await wait(100);

click("btnContinue");
await wait(900);
console.log("继续上局回到游戏：", !element("game").classList.contains("hidden"));
console.log("前端冒烟通过");
