import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const context = { window: {} };
vm.createContext(context);
vm.runInContext(
  fs.readFileSync(new URL("../web/card-view.js", import.meta.url), "utf8"),
  context,
  { filename: "card-view.js" },
);

const CV = context.window.CardView;

const fan3 = CV.fanLayout(3);
assert.equal(Math.round(fan3[0].rot), -6);
assert.equal(Math.round(fan3[1].rot), 0);
assert.equal(Math.round(fan3[2].rot), 6);
assert.equal(fan3[0].lift, 4);
assert.equal(fan3[1].lift, 0);
assert.equal(fan3[2].lift, 4);

const fan8 = CV.fanLayout(8);
assert.equal(Math.round(fan8[0].rot), -8);
assert.equal(Math.round(fan8[7].rot), 8);
assert.equal(fan8[0].lift, fan8[7].lift);
assert.equal(fan8[3].lift, fan8[4].lift);

const html = CV.cardHtml(
  { name: "桂枝", effects: ["解表散寒", "调和"], toxin: 0, kind: "功效" },
  { selected: true, data: { index: 3 }, fan: fan3[1] },
);
assert.match(html, /selected/);
assert.match(html, /data-index="3"/);
assert.match(html, /--fx:#367660/);
assert.match(html, /--rot:0.0deg/);

console.log("card-view tests OK");
