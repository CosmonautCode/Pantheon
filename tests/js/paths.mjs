// Drives the viewer's paths (paths.js) on a grid. Usage: node paths.mjs <case.json> <web dir>.
// The case: {grid, walkable, from: [x, y], to: [x, y]}. Prints the route and its tile length.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , caseFile, webDir] = process.argv;
const found = JSON.parse(fs.readFileSync(caseFile, "utf8"));
const context = { Math, Number, Array, Object, String, Set, Map, JSON, Date, Infinity };
context.window = context;
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", "paths.js"), "utf8"), context);
const P = context.window.Paths;
P.setGrid(found.grid, found.walkable);
const route = P.route(...found.from, ...found.to);
console.log(JSON.stringify({ route, length: P.length(route), tiles: P.tiles(...found.from, ...found.to) }));
