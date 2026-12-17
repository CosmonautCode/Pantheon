// Draws every building style and every open place in every state (doc 35, section 5) with a
// stub canvas, and checks nothing throws. Usage: node wear.mjs <web dir>. Prints a JSON report.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
let drawn = 0;
const ctx = new Proxy({}, {
  get(target, key) {
    if (key in target) return target[key];
    if (key === "measureText") return () => ({ width: 10 });
    if (key === "createRadialGradient") return () => ({ addColorStop() {} });
    return () => { drawn += 1; };
  },
  set(target, key, value) { target[key] = value; return true; },
});
const context = { console, Math, JSON, Number, Array, Object, String, Set, Map, parseInt };
context.window = context;
vm.createContext(context);
vm.runInContext(`window.Iso = { Cam: { zoom: 1 }, screen: (x, y, z = 0) => [x * 16 - y * 16, (x + y) * 8 - z],
  depth: (x, y) => x + y, W: 64, H: 64 };`, context);
for (const file of ["ground.js", "wear.js", "open_wear.js", "banners.js", "buildings.js"]) {
  vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", file), "utf8"), context);
}
const { Buildings, OpenWear, Wear } = context.window;
const states = Object.keys(Wear.RANK);
const kinds = Object.keys(Buildings.STYLE);
const open = [...OpenWear.OPEN];
let failures = [];
for (const kind of [...kinds, ...open]) {
  for (const state of states) {
    for (const burnt of [false, true]) {
      const p = { key: kind, kind, name: kind, x: 10, y: 10, w: 6, h: 4, door: [13, 14], open: true, state, burnt };
      try {
        if (open.includes(kind)) OpenWear.draw(ctx, p);
        else Buildings.building(ctx, p, false, 1000);
      } catch (err) {
        failures.push(`${kind}/${state}/${burnt}: ${err.message}`);
      }
    }
  }
}
// A change of state fades over two seconds, then settles.
const p = { key: "library", kind: "library", name: "x", x: 1, y: 1, w: 5, h: 3, door: [3, 4], state: "fine" };
Buildings.building(ctx, p, false, 0);
p.state = "damaged";
Buildings.building(ctx, p, false, 100);
const fading = p._since !== undefined;
Buildings.building(ctx, p, false, 2200);
const settled = p._since === undefined && p._shown === "damaged";
const out = {
  noErrors: failures.length === 0,
  drewSomething: drawn > 1000,
  fades: fading,
  settles: settled,
};
if (failures.length) console.error(failures.slice(0, 5).join("\n"));
console.log(JSON.stringify(out));
