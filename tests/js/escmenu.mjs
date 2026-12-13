// Drives the Esc menu (escmenu.js) with a stub DOM and a slow server: fast presses never stack
// menus, and the clock ends paused only when the menu ends open. Usage: node escmenu.mjs <file>.
import fs from "node:fs"; import vm from "node:vm";
const later = (ms) => new Promise((r) => setTimeout(r, ms));
const bodyKids = []; let keyHandler; const calls = []; let paused = false;
const el = () => { const e = { className: "", innerHTML: "", onclick: null, remove() { bodyKids.splice(bodyKids.indexOf(e), 1); },
  querySelector: () => ({}) }; return e; };
const document = { documentElement: { dataset: {} }, createElement: el, body: { append: (e) => bodyKids.push(e) },
  getElementById: (id) => id === "card" ? null : { innerHTML: "", querySelector: () => ({}), classList: { add() {}, remove() {}, toggle() {} } } };
const fetch = async (url, opt) => { await later(80); calls.push(url);
  if (url.includes("pause")) paused = true; if (url.includes("resume")) paused = false;
  return { ok: true, json: async () => ({ paused }) }; };
const ctx = { document, fetch, setTimeout, Promise, JSON, Date, String, Music: { start() {} },
  addEventListener: (k, f) => { keyHandler = f; } };
ctx.window = ctx; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[2], "utf8"), ctx);
const esc = () => keyHandler({ key: "Escape", repeat: false });
for (let n = 1; n <= 6; n++) {          // 6 quick presses: open, close, ... ends closed
  esc(); await later(15);
}
await later(1500);
const closedOk = bodyKids.length === 0 && paused === false;
esc(); esc(); esc(); await later(1500);  // 3 presses: ends open
console.log(JSON.stringify({ closedOk, openOk: bodyKids.length === 1 && paused === true, calls: calls.length }));
