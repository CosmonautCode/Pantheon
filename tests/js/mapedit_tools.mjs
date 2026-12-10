// Drives the map editor's working parts (mapedit_tools.js) on a real map, with a stub canvas.
// Usage: node mapedit_tools.mjs <map.json> <web dir>. Prints a JSON report.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , mapFile, webDir] = process.argv;
const ctx2d = new Proxy({}, { get: (_, n) => (n === "createImageData" ? (w, h) => ({ data: new Uint8ClampedArray(w * h * 4) }) : () => {}), set: () => true });
const canvas = () => ({ width: 0, height: 0, getContext: () => ctx2d });
const context = { document: { createElement: canvas }, structuredClone, JSON, Math, Number, Array, Object, String, Set };
context.window = context;
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(webDir, "menu", "mapedit_tools.js"), "utf8"), context);
const T = context.window.MapTools, data = JSON.parse(fs.readFileSync(mapFile, "utf8"));
const ed = T.open(data), out = {};
// The tiles the editor outlines as the Harbour's pier, on the map as saved (checked against the game).
console.log(JSON.stringify({ pier: T.pierTiles(T.open(data), ...data.places.port, data.pier_dir) }));

out.roundTrip = JSON.stringify(T.data(ed).rows) === JSON.stringify(data.rows);
T.remember(ed);
const [sx, sy] = data.places.square;
T.paint(ed, 2, 2, "#", 3);
out.painted = T.data(ed).rows[2][2] === "#" && T.data(ed).rows[1][2] === "#";
T.undo(ed);
out.undone = T.data(ed).rows[2][2] === data.rows[2][2];
T.redo(ed);
out.redone = T.data(ed).rows[2][2] === "#";
T.place(ed, "square", -5, 0, 99, 4);
out.clamped = JSON.stringify(ed.places.square) === JSON.stringify([0, 1, 20, 4]);
T.place(ed, "square", sx, sy, 10, 5);
const homes = ed.homes.length;
const id = T.addHome(ed, 30, 30);
out.houseAdded = ed.homes.length === homes + 1 && id === `home_${homes + 1}`;
T.remove(ed, id);
out.houseRemoved = ed.homes.length === homes;
out.hit = T.hit(ed, sx + 1, sy + 1)?.id === "square";
// Placing: never on water, never on another building; the Harbour only on the coast.
out.refusesWater = T.canPlace(ed, 0, 1, 3, 2).includes("dry land");
out.refusesOverlap = T.canPlace(ed, sx, sy, 3, 2).includes("overlap");
const [px, py, pw, ph] = data.places.port;
out.harbourOnCoast = ["down", "left", "right"].includes(T.pierFor(ed, px, py, pw, ph));
const [lx, ly, lw, lh] = data.places.library;
out.inlandNotCoast = T.pierFor(ed, lx, ly, lw, lh) === null;
delete ed.places.library;
out.placedAgain = T.addPlace(ed, "library", lx, ly, lw, lh) === "library" && T.canPlace(ed, lx, ly, lw, lh, "library") === "";
out.cropRefused = T.resize(ed, 20, 20) !== "";
out.grown = T.resize(ed, data.width + 4, data.height) === "" && T.data(ed).rows[0].length === data.width + 4;
console.log(JSON.stringify(out));
