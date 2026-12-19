// The Mainland's people, the zombies, the fire and the food crate (2026-12-19) with a stub canvas,
// in every camera turn. Usage: node responders.mjs <web dir>. Prints a JSON report.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
let ops = 0, shining = 0;
const ctx = new Proxy({}, {
  get: (t, key) => (key in t ? t[key] : () => { ops += 1; return { width: 10, addColorStop() {} }; }),
  set(t, key, value) { t[key] = value; if (key === "globalCompositeOperation" && value === "source-over") shining += 1; return true; },
});
const document = { createElement: () => ({ width: 0, height: 0, getContext: () => ctx }) };
const context = { console, performance, Math, JSON, Number, Array, Object, String, Set, Map, Infinity, Date, document, parseInt, devicePixelRatio: 1 };
context.window = context;
vm.createContext(context);
const FILES = ["iso", "ground", "wear", "banners", "buildings", "model_engine", "model_shapes", "model_kit", "model_houses", "model_houses2", "model_civic",
  "model_town", "model_town2", "model_people", "model_cast", "models", "homes", "model_vessels", "model_heli", "model_responders", "props", "heli", "crew", "fire", "paths", "poses", "life"];
for (const f of FILES) vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", `${f}.js`), "utf8"), context);
const { Iso, Ground, Paths, Eng, Responders, Crew, Fire, Heli, Life } = context.window;
const grid = Array.from({ length: 40 }, () => ".".repeat(40));
Ground.setGrid(grid); Paths.setGrid(grid, ".");
const spent = (draw) => { ops = 0; draw(); return ops; };
const report = { figures: 0, facing: [], working: true, streams: 0, fire: {}, shines: 0, light: 0, zombie: 0, crate: [] };

for (const facing of ["se", "sw", "ne", "nw"]) for (const o of [{}, { walk: 0.3 }, { work: true }, { firing: true }]) {
  for (const role of ["firefighter", "medic", "soldier"]) if (spent(() => Responders.draw(ctx, role, 0, 0, 1, { facing, id: 2, now: 0, ...o }))) report.figures += 1;
}

// A firefighter in front of a burning house looks at it and sprays it, from every camera turn.
const house = (fire) => ({ key: "home_1", kind: "home", name: "", x: 10, y: 10, w: 4, h: 3, door: [12, 13], state: "fine", indoor: true, open: true, fire });
const places = { home_1: house(80) };
const { draw, stream } = Responders;
let seen = null;
Responders.draw = (c, role, sx, sy, z, o) => { seen = o; draw(c, role, sx, sy, z, o); };
Responders.stream = (...a) => { report.streams += 1; stream(...a); };
Crew.walkers.set(1, { gx: 12, gy: 15.4, tx: 12, ty: 15.4, id: 1, role: "firefighter", out: true, home: false, place: "home_1" });
for (let rot = 0; rot < 4; rot++) {
  Iso.Cam.rot = rot;
  for (const [, d] of Crew.items(ctx, places, 1000)) d();
  const [, y0] = Iso.screen(12, 15.4), [, y1] = Iso.screen(12, 11.5);
  report.facing.push((seen.facing[0] === "n") === (y1 < y0)); report.working &&= seen.work;
}
Iso.Cam.rot = 0;

for (const level of [0, 10, 50, 100]) report.fire[level] = spent(() => Fire.draw(ctx, house(level), 1000));
Eng.state.pass = "lights"; shining = 0; Fire.draw(ctx, house(80), 1000); report.shines = shining; Eng.state.pass = "scene";
report.light = spent(() => Fire.ground(ctx, house(80)));

const zombie = { gx: 5, gy: 5, colour: "#888", body: { slug: "jonas", status: "zombie", place: "square" } };
report.zombie = spent(() => Life.villager(ctx, zombie, 1000));
report.crate = [5, 0].map((left) => spent(() => Heli.crate(ctx, { place: "home_1", left }, places)));
console.log(JSON.stringify(report));
