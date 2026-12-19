// The villagers' looks (model_cast.js): the cast keeps its own, and a new agent gets a look made
// from its slug, colour and role, the same every time. Usage: node cast.mjs <web dir>.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir] = process.argv;
const context = { console, Math, JSON, Number, Array, Object, String, Set, Map, parseInt };
context.window = context;
vm.createContext(context);
for (const file of ["model_engine.js", "model_cast.js"]) {
  vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", file), "utf8"), context);
}
const { Cast } = context.window;
const doctor = Cast.look("nova", "#d0457a", "the town doctor");
const again = Cast.made("nova", "#d0457a", "the town doctor");
const fisher = Cast.look("zara", "#2a7ab0", "a fisherwoman at the Harbour");
const plain = Cast.look("pip", "#55aa55", "");
console.log(JSON.stringify({
  castKeepsItsOwn: Cast.look("crash", "#000000", "anything") === Cast.CAST.crash,
  sameEveryTime: JSON.stringify(doctor) === JSON.stringify(again),
  wearsTheirColour: doctor.top === "#d0457a",
  tradeFromRole: doctor.coat === "#f4f6f8" && fisher.hands.includes("rod"),
  aPlainRoleStillGetsALook: typeof plain.hair === "string" && typeof plain.skin === "string",
}));
