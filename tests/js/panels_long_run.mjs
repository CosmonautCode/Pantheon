// Drives the viewer's side panels (panels.js) through a long run with a tiny stub DOM.
// Usage: node panels_long_run.mjs <web dir>. Prints a JSON report.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
function node(id) {
  const el = {
    id, children: [], dataset: {}, scrollTop: 0, offsetHeight: 10, textContent: "", value: "",
    classList: { add() {}, remove() {}, toggle() {} },
    parent: null,
    get lastChild() { return this.children.at(-1); },
    set innerHTML(_) { this.children = []; },
    prepend(child) { child.parent = this; this.children.unshift(child); },
    remove() { if (this.parent) this.parent.children = this.parent.children.filter((c) => c !== this); },
    querySelector() { return node(); },
  };
  return el;
}
const ids = { live: node("live"), feed: node("feed"), "feed-filter": node("feed-filter") };
const context = {
  document: { getElementById: (id) => ids[id], createElement: () => node() },
  requestAnimationFrame: (fn) => fn(), fetch: () => Promise.resolve({ json: () => ({}) }),
  JSON, Math, Number, Array, Object, String, Set, Map,
};
context.window = context;
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", "panels.js"), "utf8"), context);
const P = context.window.Panels;
const state = { agents: {}, places: {}, feed: [], seen: new Set(), turns: new Map(), gone: new Set() };

for (let t = 1; t <= 5000; t++) {
  P.onTurn(state, { type: "turn.started", turn_id: t, agent: "tilly" });
  P.onTurn(state, { type: "turn.delta", turn_id: t, agent: "tilly", text: "x".repeat(1000) });
  P.onTurn(state, { type: "turn.ended", turn_id: t, agent: "tilly", status: "done" });
}
P.onTurn(state, { type: "turn.delta", turn_id: 4990, agent: "tilly", text: "late" });
for (let e = 1; e <= 20000; e++) P.addFeed(state, { id: e, text: `event ${e}`, round: e });
P.addFeed(state, { id: 20000, text: "again", round: 1 });

const out = {
  turnsKept: state.turns.size <= 8 && ids.live.children.length === 8,
  goneCapped: state.gone.size <= 200,
  lateMessageIgnored: !state.turns.has("4990:tilly") && ids.live.children.every((c) => c.dataset.turn !== "4990:tilly"),
  seenCapped: state.seen.size <= 2000,
  feedCapped: state.feed.length === 500 && ids.feed.children.length === 300,
  duplicateIgnored: state.feed.at(-1).text === "event 20000",
};
console.log(JSON.stringify(out));
