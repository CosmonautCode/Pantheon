// Runs the Viewer or the Desk scripts in Node with a stub page and real API answers.
// Usage: node smoke.mjs <viewer|desk> <fixtures.json> <web dir>
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , which, fixturesPath, webDir] = process.argv;
const fixtures = JSON.parse(fs.readFileSync(fixturesPath, "utf8"));
const errors = [];
const calls = { fillRect: 0, fillText: 0 };

function element(id) {
  const el = {
    id, innerHTML: "", textContent: "", value: "", dataset: {}, children: [], style: {},
    classList: { add() {}, remove() {}, toggle() {} },
    insertAdjacentHTML(_, html) { el.innerHTML += html; },
    prepend(child) { el.children.unshift(child); },
    get lastChild() { return el.children[el.children.length - 1]; },
    querySelector: (sel) => element(sel), querySelectorAll: () => [],
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 768, height: 512 }),
    getContext: () => ctx, closest: () => null, remove() {},
  };
  return el;
}
const ctx = new Proxy({}, {
  get(_, name) {
    if (name === "measureText") return (t) => ({ width: String(t).length * 5 });
    if (name in calls) return () => { calls[name] += 1; };
    return typeof name === "string" && /^[a-z]/.test(name) ? () => {} : undefined;
  },
  set: () => true,
});
const elements = {};
const document = {
  getElementById: (id) => (elements[id] ||= element(id)),
  createElement: (tag) => element(tag),
  querySelectorAll: () => [],
  body: element("body"),
};
let source = null;
const frames = [];
const listeners = {};
const context = {
  console, document, setTimeout, Math, JSON, String, Number, Object, Promise, performance,
  requestAnimationFrame: (cb) => frames.push(cb),
  addEventListener: (name, cb) => ((listeners[name] ||= []).push(cb)),
  fetch: async (url) => {
    const key = fixtures[url] !== undefined ? url : url.split("?")[0];
    if (fixtures[key] === undefined) errors.push(`no fixture for ${url}`);
    return { ok: true, json: async () => fixtures[key] ?? {} };
  },
  EventSource: class { constructor() { source = this; } },
};
context.window = context;
vm.createContext(context);
process.on("unhandledRejection", (err) => errors.push(String(err && err.stack || err)));

const scripts = which === "viewer"
  ? ["viewer/draw.js", "viewer/viewer.js"]
  : ["desk/desk.js", "desk/pages.js", "desk/pages2.js"];
for (const file of scripts) {
  try {
    vm.runInContext(fs.readFileSync(path.join(webDir, file), "utf8"), context, { filename: file });
  } catch (err) { errors.push(`${file}: ${err.stack || err}`); }
}
const settle = () => new Promise((r) => setTimeout(r, 50));
await settle();
const result = { errors, calls };
if (which === "viewer") {
  for (let i = 0; i < 3 && frames.length; i++) {
    try { frames.shift()(1000 + i * 16); } catch (err) { errors.push(`frame: ${err.stack}`); }
  }
  if (!source) errors.push("no live stream opened");
  const event = fixtures["/api/world/events?limit=120"]?.at(-1);
  try {
    source?.onmessage({ data: JSON.stringify({ type: "world.event", event }) });
    source?.onmessage({ data: JSON.stringify({ type: "turn.started", agent: "mira" }) });
  } catch (err) { errors.push(`stream: ${err.stack}`); }
  await settle();
  if (fixtures["/api/world/replay"]) {
    try { await elements.replay.onclick(); await settle(); } catch (err) { errors.push(`replay: ${err.stack}`); }
    result.replayClock = elements.clock?.textContent;
  }
  result.badges = elements.badges?.innerHTML.split('class="badge').length - 1;
  result.clock = elements.clock?.textContent;
} else {
  for (const cb of listeners.load || []) cb();
  await settle();
  const pages = ["Overview", "Agents", "Relationships", "Town", "Economy", "Metrics", "Events",
    "Overseer"];
  result.pages = {};
  for (const name of pages) {
    await context.Desk.show(name);
    await settle();
    const html = elements.page.innerHTML;
    result.pages[name] = html.length;
    if (html.includes("Could not load")) errors.push(`${name}: ${html}`);
  }
}
console.log(JSON.stringify(result));
