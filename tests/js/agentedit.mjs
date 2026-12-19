// Drives the agent editor (menu/agentedit.js) with a stub page: saving, making and deleting an
// agent must not redraw the whole panel (only its list, form and buttons).
// Usage: node agentedit.mjs <web dir>. Prints a JSON report.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
let panelDraws = 0;
const nodes = {};
function node(id) {
  const el = {
    id, value: "", textContent: "", dataset: {}, handlers: {},
    _html: "",
    get innerHTML() { return this._html; },
    set innerHTML(v) {
      this._html = v;
      if (this.id === "root") panelDraws += 1;
      for (const m of v.matchAll(/id="([\w-]+)"/g)) nodes[m[1]] ||= node(m[1]);
    },
    querySelector(sel) {
      if (sel.startsWith("#")) return nodes[sel.slice(1)] || null;
      if (sel.startsWith("[data-f=")) return { value: sel.includes("home") ? "0" : "x" };
      return null;
    },
    querySelectorAll: () => [],
    addEventListener(type, fn) { this.handlers[type] = fn; },
    closest(sel) { return sel === "button" ? this : null; },
  };
  return el;
}
let agents = [{ slug: "mira", name: "Mira", role: "doctor", colour: "#fff", temperament: "", skills: {}, persona: "p", home: 1, builtin: true },
  { slug: "mine", name: "Mine", role: "", colour: "#fff", temperament: "", skills: {}, persona: "p", home: 0, builtin: false }];
const call = async (url, method = "GET", body) => {
  if (url === "/api/editor/skills") return ["crafting"];
  if (url === "/api/editor/workplaces") return ["cafe", "farm"];
  if (url === "/api/editor/ambitions") return [{ kind: "wealth", target: "", amount: 400, about: "have this many euros" }];
  if (method === "PUT") { agents = [...agents.filter((a) => a.slug !== body.slug), { ...body, builtin: false }]; return body; }
  if (method === "DELETE") { agents = agents.filter((a) => !url.endsWith(a.slug)); return {}; }
  return agents;
};
const context = { console, Promise, JSON, Set, Map, Object, Number, String, Array };
context.window = context;
context.Editor = { call, esc: (s) => String(s ?? "") };
context.Confirm = { ask: async () => true, leave: async () => true };
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(webDir, "menu", "agentedit.js"), "utf8"), context);
const root = node("root");
await context.AgentEdit.show(root, () => {});
const first = panelDraws;  // the loading skeleton, then the page
const click = async (id) => {
  const target = nodes[id];
  await nodes["ae-actions"].onclick({ target: { closest: () => target } });
};
await click("ae-save");
await nodes["ae-new"].onclick();
await click("ae-delete");
console.log(JSON.stringify({ shellOnce: first === 2, neverRedrawn: panelDraws === first, madeAndDeleted: agents.length === 2 }));
