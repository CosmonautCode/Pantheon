// Draws every building style and every open place in every state (doc 35, section 5) with a
// stub canvas, and checks nothing throws. The detailed models (models.js) are drawn too. Usage: node wear.mjs <web dir>. Prints a JSON report.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
let drawn = 0;
const ctx = new Proxy({}, {
  get(target, key) {
    if (key in target) return target[key];
    if (key === "measureText") return () => ({ width: 10 });
    if (key === "createRadialGradient" || key === "createLinearGradient") return () => ({ addColorStop() {} });
    return () => { drawn += 1; };
  },
  set(target, key, value) { target[key] = value; return true; },
});
const document = { createElement: () => ({ width: 0, height: 0, getContext: () => ctx }) };
const context = { console, Math, JSON, Number, Array, Object, String, Set, Map, parseInt, document, devicePixelRatio: 1, performance };
context.window = context;
vm.createContext(context);
const MODELS = ["model_engine.js", "model_shapes.js", "model_kit.js", "model_houses.js", "model_houses2.js",
  "model_civic.js", "model_town.js", "model_town2.js", "model_people.js", "model_cast.js", "models.js", "homes.js"];
for (const file of ["iso.js", "ground.js", "wear.js", "open_wear.js", "banners.js", "buildings.js", ...MODELS]) {
  vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", file), "utf8"), context);
}
const { Buildings, OpenWear, Wear, Models } = context.window;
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
const modelled = kinds.filter((kind) => Models.has({ kind }));
const out = {
  noErrors: failures.length === 0,
  modelsDrawn: modelled.length >= 14,
  drewSomething: drawn > 1000,
  fades: fading,
  settles: settled,
};
if (failures.length) console.error(failures.slice(0, 5).join("\n"));
console.log(JSON.stringify(out));
