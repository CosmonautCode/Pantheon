// The open places, the woods and the road textures (2026-12-19) with a stub canvas: every place
// draws in every camera turn by day and by night, a second frame draws no new images, the woods
// are half cone trees and half spruce from a few images, and the terrain lays the places' ground.
// Usage: node outdoor.mjs <web dir>. Prints a JSON report.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
let ops = 0;
const ctx = new Proxy({}, {
  get(target, key) {
    if (key in target) return target[key];
    if (key === "measureText") return () => ({ width: 10 });
    if (key === "createRadialGradient" || key === "createLinearGradient") return () => ({ addColorStop() {} });
    return () => { ops += 1; };
  },
  set(target, key, value) { target[key] = value; return true; },
});
const document = { createElement: () => ({ width: 0, height: 0, getContext: () => ctx }) };
const context = { console, Math, JSON, Number, Array, Object, String, Set, Map, parseInt, document, devicePixelRatio: 1, performance, Infinity };
context.window = context;
vm.createContext(context);
const FILES = ["iso", "ground", "ground_tex", "wear", "open_wear", "model_engine", "model_shapes", "model_kit", "model_houses", "model_houses2",
  "model_trees", "trees", "model_outdoor", "model_outdoor_parts", "model_outdoor2", "model_outdoor3", "model_outdoor4", "outdoor",
  "model_vessels", "model_heli", "boat", "heli"];
for (const f of FILES) vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", `${f}.js`), "utf8"), context);
const { Iso, Ground, GroundTex, Outdoor, Trees, Eng, Boat, Heli } = context.window;

const report = { failures: [], items: {}, newImagesSecondFrame: 0, treeImages: 0, kinds: [0, 0], groundOps: 0, graves: [], deckFar: 0, deckNear: 0, craft: 0, pier: 0 };
const rows = Array.from({ length: 40 }, (_, y) => [...Array(60)].map((_, x) => (x < 3 ? "~" : y === 20 ? "." : x === 3 && y < 12 ? "W" : y > 30 ? "T" : '"')).join(""));
Ground.setGrid(rows);
const SIZES = { square: [10, 5], market: [9, 3], port: [5, 2], park: [7, 2], farm: [10, 4], olive_grove: [8, 4], graveyard: [6, 3] };
const places = Object.entries(SIZES).map(([kind, [w, h]], i) => ({ key: kind, kind, x: 6 + (i % 3) * 14, y: 2 + Math.floor(i / 3) * 6, w, h, door: [6 + (i % 3) * 14 + Math.floor(w / 2), 2 + Math.floor(i / 3) * 6 + h], open: true, state: "fine" }));

const frame = () => {
  for (const p of places) for (const pass of ["scene", "lights"]) {
    Eng.state.pass = pass;
    for (const it of Outdoor.items(p, 7)) Outdoor.prop(ctx, it);
  }
  Eng.state.pass = "scene";
};
for (let rot = 0; rot < 4; rot++) {
  Iso.Cam.rot = rot; Iso.Cam.zoom = 1.6;
  try {
    Outdoor.frame(); frame();
    for (const p of places) report.items[p.kind] = Outdoor.items(p, 7).length;
    const before = Outdoor.pace.drawn;
    Outdoor.frame(); frame();   // the same view again: every prop is an image already
    report.newImagesSecondFrame += Outdoor.pace.drawn - before;
  } catch (err) { report.failures.push(`turn ${rot}: ${err.stack.split("\n").slice(0, 3).join(" | ")}`); }
}
Iso.Cam.rot = 0;
const yard = places.find((p) => p.kind === "graveyard");
report.graves = [0, 3, 9].map((n) => Outdoor.items(yard, n).length);

// The woods: many trees, a few images.
try {
  const made = new Set();
  for (let y = 0; y < 40; y++) for (let x = 0; x < 60; x++) { Trees.draw(ctx, x, y, 1000); const [k, s] = Trees.pick(x, y); made.add(`${k}|${s}`); report.kinds[k] += 1; }
  report.treeImages = made.size;
} catch (err) { report.failures.push(`trees: ${err.message}`); }

// The terrain with and without the open places' ground.
try {
  Ground.setPlaces([]); ops = 0; Ground.draw(ctx, 1); const bare = ops;
  Ground.setPlaces(places); ops = 0; Ground.draw(ctx, 1);
  report.groundOps = ops - bare;
} catch (err) { report.failures.push(`ground: ${err.stack.split("\n").slice(0, 3).join(" | ")}`); }

// Close in, the quay's planks are drawn again over the stretched terrain; farther out they are not.
const deck = [[3, 2], [3, 3], [3, 4]], all = () => true;
Iso.Cam.zoom = 1.2; ops = 0; GroundTex.deck(ctx, deck, all); report.deckFar = ops;
Iso.Cam.zoom = 2.6; ops = 0; GroundTex.deck(ctx, deck, all); report.deckNear = ops;

// The boat and the helicopter in every turn and heading, by day and by night; a pier tile.
try {
  for (let rot = 0; rot < 4; rot++) for (const dir of [[1, 0], [0, 1], [-1, 0], [0, -1]]) for (const pass of ["scene", "lights"]) {
    Iso.Cam.rot = rot; Eng.state.pass = pass; ops = 0;
    Boat.draw(ctx, 20, 20, 1000, dir, pass === "lights");
    for (const kind of ["food", "medics", "firefighters", "soldiers"]) {
      const sky = [20, 20, 30, dir[0] * 0.1, dir[1] * 0.1]; sky.kind = kind; sky.rotor = 1;
      Heli.body(ctx, 0, 0, 1000, sky);
    }
    if (ops > 0) report.craft += 1;
  }
  Eng.state.pass = "scene"; ops = 0; GroundTex.pierTile(ctx, 3, 5); report.pier = ops;
} catch (err) { report.failures.push(`craft: ${err.stack.split("\n").slice(0, 3).join(" | ")}`); }

console.log(JSON.stringify(report));
