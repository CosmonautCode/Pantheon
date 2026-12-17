// Opens the Anchor's building card with a stub page and prints its HTML.
// Usage: node placecard.mjs <web dir> <place JSON>.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [, , webDir, place] = process.argv;
const made = {};
const element = (id) => (made[id] ??= { innerHTML: "", classList: { remove() {}, add() {} } });
const context = {
  console, document: { getElementById: element },
  fetch: async () => ({ ok: true, json: async () => JSON.parse(place) }),
};
context.window = context;
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(webDir, "viewer", "placecard.js"), "utf8"), context);
await context.window.PlaceCard.open({}, "tavern");
console.log(made.card.innerHTML);
