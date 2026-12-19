// The Mainland's helicopters, their crews, the held items and a boarded home (doc 35) with a stub
// canvas. Usage: node crew.mjs <web dir>. Prints a JSON report.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
const ctx = new Proxy({}, {
  get: (t, key) => (key in t ? t[key] : () => ({ width: 10, addColorStop() {} })),
  set(t, key, value) { t[key] = value; return true; },
});
const document = { createElement: () => ({ width: 0, height: 0, getContext: () => ctx }) };
const context = { console, performance, Math, JSON, Number, Array, Object, String, Set, Map, Infinity, Date, document, parseInt, devicePixelRatio: 1 };
context.window = context;
vm.createContext(context);
const models = ["model_engine", "model_shapes", "model_kit", "model_houses", "model_houses2", "model_civic",
  "model_town", "model_town2", "model_people", "model_cast", "models", "homes", "model_vessels", "model_heli", "model_responders"];  // the detailed models (life.js, buildings.js, heli.js)
for (const f of ["iso", "ground", "wear", "banners", "buildings", ...models, "props", "heli", "crew", "paths", "poses", "life"]) {
  vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", `${f}.js`), "utf8"), context);
}
const { Props, Heli, Crew, Paths, Poses, Life, Buildings, Ground } = context.window;
const grid = Array.from({ length: 40 }, () => ".".repeat(40));
Ground.setGrid(grid); Paths.setGrid(grid, ".");
const place = (key, x, y, extra = {}) => ({ key, name: key, kind: "home", x, y, w: 4, h: 3, door: [x + 2, y + 2], indoor: true, open: true, state: "fine", ...extra });
const places = { square: place("square", 4, 4, { indoor: false }), workshop: place("workshop", 30, 30, { fire: 60 }) };
const report = { drew: 0 };

for (const name of Props.names) Props.draw(ctx, name, 0, 0, 1, { facing: -1, angle: 0.3 });
Props.flash(ctx, 0, 0, 1, 0, 1, 14);
for (const kind of ["talk", "eat", "work", "carry", "throw", "shoot"]) {
  for (const at of ["farm", "port", "workshop", "market", "library", "tavern", "site_1"]) {
    Life.villager(ctx, { body: { slug: "rex", place: at, status: "awake" }, gx: 5, gy: 5, gun: "revolver", panic: true, colour: "#888", hair: "#333", doing: { kind, until: 2000, place: at } }, 500);
  }
}
for (const boarded of [true, false]) Buildings.building(ctx, place("home_1", 9, 9, { boarded }), false, 0);

const world = { round: 3, flights: [], visitors: [] };
let now = 0;
const step = (ms) => {
  for (const end = now + ms; now < end; now += 50) {
    Heli.update(world.flights, now); Crew.update(world, places, now);
    for (const [, draw] of Crew.items(ctx, places, now)) { draw(); report.drew += 1; }
    for (const c of Heli.craft(places, now)) Heli.body(ctx, 0, 0, now, c);
  }
};
const out = () => [...Crew.walkers.values()].filter((w) => w.out).length;
const crafts = () => Heli.craft(places, now);
step(100);
world.flights = [{ id: 1, kind: "firefighters", role: "firefighter", place: "square", phase: "landing" }];
world.visitors = [1, 2, 3, 4].map((id) => ({ id, flight: 1, role: "firefighter", place: "square" }));
step(3000);
report.outWhileFlying = out(); report.flying = crafts()[0].flying;
step(6000);
report.outAfterLanding = out(); report.waits = !crafts()[0].flying;
world.visitors.forEach((v) => (v.place = "workshop"));
step(1000);
const w = Crew.walkers.get(1);
report.walking = w.moving && w.gx < 25;
step(20000);
report.arrived = !w.moving && Math.hypot(w.gx - 32, w.gy - 32) < 5; report.stillThere = crafts().length === 1 && !crafts()[0].flying;
Crew.fire("workshop", now);
world.flights = []; world.visitors = [];
step(2000);
const [c] = crafts();
report.noseFirst = c.flying && c[3] < 0; report.crewAboard = out() === 0;
step(9000);
report.gone = crafts().length === 0;
// A villager faces the way they walk on the map; standing, they keep it while the camera moves.
const Iso = context.window.Iso;
const v = { gx: 5, gy: 5, moving: true };
Life.faceOf(v); v.gx = 5.5; const east = Life.faceOf(v);
v.moving = false; Iso.Cam.x += 300; Iso.Cam.zoom *= 1.7; v.gx += 0.0001;
const kept = [1, 2, 3].map(() => Life.faceOf(v)).every((f) => f === east);
Iso.Cam.rot = 2; const turned = Life.faceOf(v); Iso.Cam.rot = 0;
report.facing = east === "se" && kept && turned === "nw";
console.log(JSON.stringify(report));
