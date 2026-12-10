// Drives the Desk's page changes (desk.js) with a stub DOM: crossfades, the skeleton for slow
// pages, fast clicks and live refreshes during a fade. Usage: node desk_fade.mjs <web dir>.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
const body = { children: [] };
// Setting cssText replaces every inline style, as in a browser.
function style() {
  const s = { opacity: "", visibility: "", text: "" };
  return Object.defineProperty(s, "cssText", {
    get: () => s.text, set: (v) => { s.text = v; s.opacity = ""; s.visibility = v.includes("visibility:hidden") ? "hidden" : ""; },
  });
}
function node(id = "", parent = null) {
  const el = {
    id, parent, children: [], style: style(), dataset: {},
    cls: new Set(), html: "", offsetLeft: 0, offsetTop: 0, clientWidth: 800, clientHeight: 600, scrollTop: 0,
    get classList() {
      const c = el.cls;
      return { add: (...n) => n.forEach((x) => c.add(x)), remove: (...n) => n.forEach((x) => c.delete(x)),
        contains: (x) => c.has(x), toggle: (x, on = !c.has(x)) => (on ? c.add(x) : c.delete(x)) };
    },
    get childElementCount() { return el.html ? 1 : 0; },
    get isConnected() { return el.parent !== null; },
    get offsetWidth() { return 800; },
    set innerHTML(v) { el.html = v; }, get innerHTML() { return el.html; },
    removeAttribute(a) { if (a === "id") el.id = ""; },
    getBoundingClientRect: () => ({}),
    cloneNode() { const c = node("", null); el.cls.forEach((x) => c.cls.add(x)); return c; },
    after(n) { const s = el.parent.children; s.splice(s.indexOf(el) + 1, 0, n); n.parent = el.parent; n.inserted = (n.inserted || 0) + 1; },
    replaceWith(n) { if (n.parent) n.remove(); const s = el.parent.children; s[s.indexOf(el)] = n; n.parent = el.parent; el.parent = null; n.inserted = (n.inserted || 0) + 1; },
    remove() { if (el.parent) { el.parent.children = el.parent.children.filter((c) => c !== el); el.parent = null; } },
    querySelector: () => null, querySelectorAll: () => [],
  };
  return el;
}
const main = node("", body);
const world = node("world-view", main), page = node("page", main);
page.cls.add("page"); page.cls.add("hidden");
main.children = [world, page];
const all = () => main.children;
const document = {
  body: node(), activeElement: null,
  getElementById: (id) => all().find((c) => c.id === id) || null,
  querySelectorAll: (sel) => (sel === ".page-ghost" ? all().filter((c) => c.cls.has("page-ghost")) : []),
};
const later = (ms) => new Promise((r) => setTimeout(r, ms));
const context = { document, setTimeout, clearTimeout, Promise, Set, Map, String, Number, Array, Object, JSON,
  matchMedia: () => ({ matches: false }), location: { pathname: "/sim" }, Event: class {}, fetch: () => Promise.reject() };
context.window = context;
context.window.dispatchEvent = () => {};
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(webDir, "desk", "desk.js"), "utf8"), context);
const Desk = context.window.Desk;
Desk.skeleton = (name) => `skeleton ${name}`;
Desk.register("Fast", async (el) => { el.innerHTML = "Fast page"; });
Desk.register("Slow", async (el) => { await later(800); el.innerHTML = "Slow page"; });
Desk.register("Broken", async () => { throw { detail: "no data" }; });
const shown = () => document.getElementById("page");
const out = {};

// From the World: the skeleton fades in on #page, then the page crossfades over it.
const first = Desk.show("Slow");
await later(50);
out.skeletonFromWorld = shown().html === "skeleton Slow" && shown().cls.has("fade-in");
await first;
out.slowShown = shown().html === "Slow page" && all().length === 2;
// A slow page: old page -> skeleton -> new page, each a crossfade.
const slow = Desk.show("Slow");
await later(200); // the skeleton fades in over the old page, which fades out
const sk = all().find((c) => c.html === "skeleton Slow");
out.skeletonFading = sk?.cls.has("page-ghost") && sk.style.opacity === "1" && shown().style.opacity === "0";
Desk.show("Slow", null, true); // a live refresh during the fade waits
out.liveWaits = all().length === 4; // world, old page, skeleton, the new page drawn out of sight
await later(300);
out.skeletonShown = shown().html === "skeleton Slow" && shown().style.cssText === "";
await slow;
out.noGhostsLeft = all().length === 2 && !shown().cls.has("page-ghost") && shown().style.cssText === "";
// A fast page: straight from the old page to the new one, no skeleton between.
const fast = Desk.show("Fast");
await later(150);
out.fastNoSkeleton = all().every((c) => c.html !== "skeleton Fast");
await fast;
out.fastShown = shown().html === "Fast page" && shown().style.opacity === "";
out.neverMoved = shown().inserted === 1; // a moved node restarts its CSS animations
// Fast clicks: only the last page you clicked stays.
Desk.show("Slow"); await later(30); Desk.show("Fast"); await later(30);
await Desk.show("Slow");
await later(900);
out.lastClickWins = shown().html === "Slow page" && all().length === 2 && Desk.busy === false;
await Desk.show("Broken");
out.errorFadesIn = shown().html.includes("Could not load: no data");
// A live refresh swaps at once.
await Desk.show("Fast", null, true);
out.liveSwap = shown().html === "Fast page" && all().length === 2;
// Fast sub-tab clicks redraw in place from the data the page last loaded; the last tab wins.
let tabNow = "a";
Desk.register("Tabbed", async (el) => { if (!Desk.tabbing) await later(300); el.innerHTML = `tab ${tabNow}`; });
await Desk.show("Tabbed");
for (const t of ["b", "c", "d"]) { tabNow = t; Desk.show("Tabbed", null, true, true); await later(5); }
await later(400);
out.lastTabWins = shown().html === "tab d" && all().length === 2 && Desk.busy === false;
console.log(JSON.stringify(out));
