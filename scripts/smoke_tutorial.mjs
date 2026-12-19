/**
 * 教程冒烟：用最小 DOM 垫片跑 card-view.js + tutorial.js。
 * 流程：第 1 回合对证、第 2 回合毒/证候、第 3 回合附子+白术药对。
 * 用法：node scripts/smoke_tutorial.mjs
 */
import fs from "node:fs";
import vm from "node:vm";

const elements = new Map();
const handlers = new Map();

function makeElement(id) {
  const classes = new Set();
  return {
    id,
    innerHTML: "",
    textContent: "",
    dataset: {},
    style: {},
    children: [],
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
  };
}

function element(id) {
  if (!elements.has(id)) elements.set(id, makeElement(id));
  return elements.get(id);
}

globalThis.window = globalThis;
globalThis.document = {
  getElementById: element,
  addEventListener: () => {},
};
globalThis.location = { href: "" };
globalThis.setTimeout = setTimeout;
globalThis.clearTimeout = clearTimeout;

function load(name) {
  const source = fs.readFileSync(new URL(`../web/${name}`, import.meta.url), "utf-8");
  vm.runInThisContext(source, { filename: name });
}

function fakeTarget(match) {
  return { closest: (selector) => (match(selector) ? { dataset: match(selector), disabled: false } : null) };
}

function clickCard(name) {
  handlers.get("hand:click")({
    target: fakeTarget((selector) => (selector === ".card" ? { name } : null)),
  });
}

function action(name) {
  handlers.get("actions:click")({
    target: fakeTarget((selector) =>
      selector === "[data-action]" ? { action: name } : null
    ),
  });
}

function overlayAction(name) {
  handlers.get("overlay:click")({
    target: fakeTarget((selector) =>
      selector === "[data-action]" ? { action: name } : null
    ),
  });
}

load("card-view.js");
load("tutorial.js");

function playTwo(first, second) {
  clickCard(first);
  action("play");
  clickCard(second);
  action("play");
  action("end");
}

playTwo("桂枝", "桔梗");
console.log("第 1 回合结算：", element("overlay").innerHTML.includes("回合完成"));
overlayAction("nextRound");

playTwo("麻黄", "黄芩");
console.log("第 2 回合结算：", element("overlay").innerHTML.includes("回合完成"));
overlayAction("nextRound");

clickCard("附子");
clickCard("白术");
action("fuse");
console.log("配伍生成：", element("log").innerHTML.includes("温阳健脾"));
action("playFusion");
console.log("方效回血：", element("log").innerHTML.includes("温阳健脾"));
action("end");
console.log("教程完成：", element("overlay").innerHTML.includes("教程完成"));
console.log("总结含方效：", element("overlay").innerHTML.includes("温阳健脾"));
console.log("教程冒烟通过");
