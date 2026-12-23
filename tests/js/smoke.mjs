// Runs the Viewer or the Desk scripts in Node with a stub page and real API answers.
// Usage: node smoke.mjs <viewer|desk> <fixtures.json> <web dir>
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , which, fixturesPath, webDir] = process.argv;
const fixtures = JSON.parse(fs.readFileSync(fixturesPath, "utf8"));
const errors = [];
const calls = { fillRect: 0, fillText: 0, fill: 0 };

function element(id) {
  const el = {
    id, innerHTML: "", textContent: "", value: "", dataset: {}, children: [], style: {},
    classes: new Set(),
    classList: {
      add: (...n) => n.forEach((c) => el.classes.add(c)), remove: (...n) => n.forEach((c) => el.classes.delete(c)),
      toggle: (c, on = !el.classes.has(c)) => (on ? el.classes.add(c) : el.classes.delete(c)), contains: (c) => el.classes.has(c),
    },
    get childElementCount() { return el.innerHTML ? 1 : 0; },
    isConnected: true, offsetWidth: 768,
    removeAttribute(name) { if (name === "id") el.id = ""; },
    cloneNode: () => element(""), after() {},
    replaceWith(other) { if (el.id) elements[el.id] = other; },
    insertAdjacentHTML(_, html) { el.innerHTML += html; },
    prepend(child) { el.children.unshift(child); },
    appendChild(child) { el.children.push(child); return child; },
    get lastChild() { return el.children[el.children.length - 1]; },
    querySelector: (sel) => element(sel), querySelectorAll: () => [],
    getBoundingClientRect: () => el.rect || ({ left: 0, top: 0, width: 768, height: 512 }),
    getContext: () => ctx, closest: () => null, remove() {},
    addEventListener: (name, cb) => ((el.listeners ||= {})[name] = cb),
    width: 0, height: 0,
  };
  let own = id; // setting an id registers the node, so getElementById finds the new #page
  Object.defineProperty(el, "id", { get: () => own, set: (v) => { own = v; if (v) elements[v] = el; } });
  return el;
}
const ctx = new Proxy({}, {
  get(_, name) {
    if (name === "measureText") return (t) => ({ width: String(t).length * 5 });
    if (name === "drawImage") return (source) => {
      if (source && (source.width === 0 || source.height === 0)) throw new Error("empty canvas passed to drawImage");
    };
    if (name in calls) return () => { calls[name] += 1; };
    return typeof name === "string" && /^[a-z]/.test(name) ? () => ctx : undefined;
  },
  set: () => true,
});
const elements = {};
const document = {
  documentElement: { dataset: {} },  // the page marks read-only mode here
  getElementById: (id) => (elements[id] ||= element(id)),
  createElement: (tag) => element(tag),
  querySelectorAll: () => [],
  body: element("body"),
};
let source = null;
const frames = [];
const listeners = {};
const context = {
  console, document, setTimeout, clearTimeout, setInterval: () => 0, clearInterval: () => {}, Date, Math, JSON, String, Number, Object, Promise,
  performance, devicePixelRatio: 1, Set, Map, Array, RegExp, Event: class { constructor(t) { this.type = t; } },
  dispatchEvent: () => true, location: { protocol: "http:", pathname: "/viewer/index.html", hash: which === "desk" ? "#desk" : "" },
  requestAnimationFrame: (cb) => frames.push(cb),
  addEventListener: (name, cb) => ((listeners[name] ||= []).push(cb)),
  removeEventListener: () => {},
  fetch: async (url) => {
    const key = fixtures[url] !== undefined ? url : url.split("?")[0];
    if (fixtures[key] === undefined) errors.push(`no fixture for ${url}`);
    return { ok: true, json: async () => fixtures[key] ?? {} };
  },
  EventSource: class { constructor() { source = this; } },
  // The theme music (menu/music.js): an element that plays at once and is silent.
  Audio: class { constructor() { this.paused = true; this.volume = 0; } play() { this.paused = false; return Promise.resolve(); } pause() { this.paused = true; } },
};
context.window = context;
vm.createContext(context);
process.on("unhandledRejection", (err) => errors.push(String(err && err.stack || err)));

// The one page loads every script, in the order index.html lists them.
const html = fs.readFileSync(path.join(webDir, "viewer", "index.html"), "utf8");
const scripts = [...html.matchAll(/<script src="\.\.\/([^"]+)"/g)].map((m) => m[1]);  // relative to viewer/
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
  try {
    for (const cb of listeners.keydown || []) cb({ key: "q", target: { tagName: "CANVAS" }, preventDefault() {} });
    elements.map.listeners?.wheel?.({ deltaY: -1, clientX: 100, clientY: 100, preventDefault() {} });
    frames.shift()?.(2000);
    source?.onmessage({ data: JSON.stringify({ type: "turn.started", agent: "mira", turn_id: 1, kind: "regular", place: "home_1" }) });
    source?.onmessage({ data: JSON.stringify({ type: "turn.delta", agent: "mira", turn_id: 1, kind: "text", text: "I should eat." }) });
    source?.onmessage({ data: JSON.stringify({ type: "turn.tool", agent: "mira", turn_id: 1, tool: "eat", args: { item: "bread" }, result: "ok", refused: false }) });
    source?.onmessage({ data: JSON.stringify({ type: "turn.ended", agent: "mira", turn_id: 1, status: "done", mood: "full" }) });
  } catch (err) { errors.push(`camera or live: ${err.stack}`); }
  result.live = elements.live?.children.length ?? 0;
  const event = fixtures["/api/world/events?limit=150"]?.at(-1);
  try {
    source?.onmessage({ data: JSON.stringify({ type: "world.event", event }) });
    source?.onmessage({ data: JSON.stringify({ type: "turn.started", agent: "mira" }) });
  } catch (err) { errors.push(`stream: ${err.stack}`); }
  await settle();
  if (fixtures["/api/world/replay"]) {
    try { await elements.replay.onclick(); await settle(); } catch (err) { errors.push(`replay: ${err.stack}`); }
    result.replayClock = elements.clock?.textContent;
    try { await elements.replay.onclick(); await settle(); } catch (err) { errors.push(`replay end: ${err.stack}`); }
    result.replayLeft = { clock: elements.clock?.textContent, button: elements.replay.textContent,
      bar: elements["replay-round"].classList.contains("hidden"), body: document.body.classList.contains("replaying") };
  }
  result.badges = elements.badges?.innerHTML.split('class="badge').length - 1;
  result.clock = elements.clock?.textContent;
  const mapSize = [elements.map.width, elements.map.height];
  elements.stage.rect = { left: 0, top: 0, width: 0, height: 0 };
  (listeners.resize || []).forEach((cb) => cb());
  try { frames.shift()?.(3000); } catch (err) { errors.push(`hidden frame: ${err.stack}`); }
  result.hiddenCanvasPreserved = elements.map.width === mapSize[0] && elements.map.height === mapSize[1] && mapSize[0] > 0;
  elements.stage.rect = { left: 0, top: 0, width: 768, height: 512 };
  (listeners.resize || []).forEach((cb) => cb());
  try { frames.shift()?.(3016); } catch (err) { errors.push(`restored frame: ${err.stack}`); }
} else {
  for (const cb of listeners.load || []) cb();
  await settle();
  const pages = ["Overview", "Timeline", "Agents", "Relationships", "Government", "Economy", "Insights", "Events",
    "Overseer", "World"];
  result.pages = {};
  for (const name of pages) {
    await context.Desk.show(name);
    await settle();
    const html = elements.page.innerHTML;
    result.pages[name] = html.length;
    if (html.includes("Could not load")) errors.push(`${name}: ${html}`);
  }
  // Every Insights chart of every topic draws (the page shows one topic at a time and hides a
  // chart's error in its card, so each is drawn here directly).
  const { chartsOf, TOPICS } = context.Desk.insightCharts;
  const m = { ...fixtures["/api/metrics"], breakdowns: fixtures["/api/metrics/breakdowns"] };
  const draw = chartsOf(fixtures["/api/metrics/history?limit=400"],
    Object.fromEntries(fixtures["/api/agents"].map((a) => [a.slug, a])));
  result.charts = 0;
  for (const topic of Object.values(TOPICS)) for (const id of topic.charts) {
    try { draw[id](element(`chart-${id}`), m); result.charts++; } catch (err) { errors.push(`chart ${id}: ${err.stack}`); }
  }
}
console.log(JSON.stringify(result));
