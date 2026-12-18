// The villagers' looks (the user's designs of 2026-12-18): the cast by slug, and for any other
// agent (one the user creates, or the player) a look made up from its slug, colour and role, the
// same every time: skin, hair, clothes and the things of its trade.
(() => {
"use strict";
const SK = ["#f6d5b8", "#eebf98", "#d9a274", "#b97c50", "#8d5a3a", "#64402a"];
const HAIRS = ["short", "crop", "messy", "curly", "slick", "spiky", "ponytail", "long", "bun", "braid"];
const HAIR_COLOURS = ["#1c1410", "#3a2414", "#5e3c22", "#8a5a32", "#b07a3a", "#c4562a", "#d9b46a", "#9a9a98"];
const LEGS = ["#3b3f52", "#2f4a6a", "#4a3b33", "#3a3a44", "#5a4a3a"];

const CAST = {
  mira: { name: "Mira", top: "#2a2a30", coat: "#f4f6f8", skin: SK[4], hair: "bun", hairColour: "#1c1414", legs: "#2a2a30", extras: ["stethoscope"], brows: true },
  jonas: { name: "Jonas", top: "#c9b48a", legs: "#6f7d32", skin: SK[2], hair: "short", hairColour: "#6b4a2a", hat: "straw", beard: true, extras: ["overalls"], size: 1.04 },
  odette: { name: "Odette", top: "#8e4585", sleeve: "#8e4585", legs: "#5a4a62", skin: SK[0], hair: "long", hairColour: "#8a3a22", glasses: true, hands: ["book"], blush: true },
  rex: { name: "Rex", top: "#27408b", legs: "#1e2c55", skin: SK[1], hair: "crop", hairColour: "#4a3a2a", hat: "cap", hatColour: "#1d2f66", moustache: true, brows: "stern", frown: true, extras: ["uniform"], size: 1.05 },
  tilly: { name: "Tilly", top: "#e8862a", legs: "#4a3b33", skin: SK[0], hair: "ponytail", hairColour: "#c4562a", freckles: true, blush: true, extras: ["apron"], hands: ["mug"] },
  silas: { name: "Silas", top: "#e9e4da", vest: "#7c7c80", legs: "#4a4a50", skin: SK[2], hair: "short", hairColour: "#9a9a98", hat: "flatcap", hatColour: "#6d665c", beard: true, extras: ["vest"], hands: ["coin"] },
  bram: { name: "Bram", top: "#c0392b", legs: "#3a3a44", skin: SK[3], hair: "short", hairColour: "#2a1e16", hat: "fedora", hatColour: "#5a4a3a", extras: ["satchel", "coatcollar"], hands: ["notepad"] },
  cyrus: { name: "Cyrus", top: "#2d2d38", legs: "#2d2d38", tie: "#d4af37", skin: SK[2], hair: "slick", hairColour: "#141010", extras: ["suit"], grin: true, size: 1.03 },
  nell: { name: "Nell", top: "#7b4a2e", legs: "#4a3022", apron: "#efe4cc", skin: SK[1], hair: "curly", hairColour: "#8c2e1e", blush: true, extras: ["apron"], hands: ["mug"] },
  hugo: { name: "Hugo", top: "#2e5e4e", legs: "#23463b", tie: "#c9a23a", skin: SK[5], hair: "bald", hairColour: "#2a2420", glasses: true, extras: ["suit"] },
  agnes: { name: "Agnes", top: "#5a5a6e", coat: "#4a4a5c", legs: "#3a3a44", skin: SK[0], hair: "bun", hairColour: "#cfcfd4", extras: ["shawl"], shawl: "#6b5a7a", hands: ["shovel"], frown: true },
  vince: { name: "Vince", top: "#2a2228", coat: "#6b2d5c", legs: "#24202a", skin: SK[2], hair: "slick", hairColour: "#1a1418", hat: "fedora", hatColour: "#2a2228", stubble: true, brows: "stern", extras: ["coatcollar"] },
  rosa: { name: "Rosa", top: "#2a7ab0", legs: "#2e3a4a", shoes: "#e0b830", skin: SK[4], hair: "braid", hairColour: "#1a1210", hat: "beanie", hatColour: "#c2412f", hands: ["rod"] },
  moba: { name: "Moba", top: "#00b894", legs: "#e9e4d6", skin: SK[1], hair: "messy", hairColour: "#6b4528", grin: true, extras: ["polo"], hands: ["club"] },
  finch: { name: "Finch", top: "#e67e22", legs: "#3e4a5a", skin: SK[1], hair: "messy", hairColour: "#5a3a22", grin: true, freckles: true, extras: ["hood"], size: 0.9 },
  kodi: { name: "Kodi", top: "#3a6ea5", jacket: "#7a4a2a", sleeve: "#7a4a2a", legs: "#2f4a6a", skin: SK[1], hair: "messy", hairColour: "#6a4226", extras: ["jacket", "toolbelt"], hands: ["wrench"] },
  waffles: { name: "Waffles", top: "#8b5a2b", legs: "#3a3a48", skin: SK[0], hair: "short", hairColour: "#7a5a3a", stubble: true, extras: ["hood", "headphones"], size: 1.03 },
  crash: { name: "Crash", top: "#6c5ce7", jacket: "#26242a", sleeve: "#26242a", legs: "#34344a", skin: SK[0], hair: "short", hairColour: "#5e3c22", grin: true, extras: ["jacket"], size: 1.02 },
};

// The trades a role names, and what each wears or carries (the first that matches is used).
const TRADES = [
  [/doctor|nurse|medic|clinic|surgeon|healer/, { coat: "#f4f6f8", extras: ["stethoscope"] }],
  [/farm|grow|garden|olive|shepherd/, { hat: "straw", extras: ["overalls"], legs: "#6f7d32" }],
  [/fish|sailor|harbou?r|boat|port|sea/, { hat: "beanie", hands: ["rod"] }],
  [/constable|police|guard|watch|officer|sheriff|soldier/, { hat: "cap", hatColour: "#1d2f66", extras: ["uniform"] }],
  [/bank|financ|account|treasur|clerk|mayor|governor|politic|lawyer|judge|council/, { extras: ["suit"], tie: "#c9a23a" }],
  [/cook|chef|cafe|baker|kitchen|tavern|bar|landlad|innkeep|waiter/, { extras: ["apron"], hands: ["mug"] }],
  [/engineer|electric|mechanic|builder|carpenter|smith|workshop|plumb/, { extras: ["toolbelt"], hands: ["wrench"] }],
  [/librar|teacher|scholar|student|professor|writer|poet|historian/, { glasses: true, hands: ["book"] }],
  [/report|journal|press|news|editor/, { hat: "fedora", extras: ["satchel"], hands: ["notepad"] }],
  [/gamer|stream|program|coder|hacker/, { extras: ["hood", "headphones"] }],
  [/golf/, { extras: ["polo"], hands: ["club"] }],
  [/grave|undertak/, { coat: "#4a4a5c", hands: ["shovel"] }],
  [/trade|merchant|market|shop|seller|vendor/, { vest: "#7c7c80", extras: ["vest"], hands: ["coin"] }],
  [/criminal|thief|smuggl|crook/, { coat: "#3a2a38", hat: "fedora", hatColour: "#2a2228", stubble: true }],
];
const CASUAL = [{ extras: ["hood"] }, { extras: ["jacket"] }, { extras: ["vest"] }, {}];

function unit(text) {  // a number in [0, 1) from text, the same every time
  let h = 2166136261;
  for (const c of text) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
}

// A look for an agent that is not in the cast: made up from its slug, colour and role.
function made(slug, colour, role) {
  const at = (k) => unit(`${slug}:${k}`), pick = (list, k) => list[Math.floor(at(k) * list.length)];
  const top = /^#[0-9a-f]{6}$/i.test(colour || "") ? colour : "#8fbf8f";
  const L = { name: slug, top, legs: pick(LEGS, "legs"), skin: pick(SK, "skin"), hair: pick(HAIRS, "hair"),
    hairColour: pick(HAIR_COLOURS, "hc"), extras: [], hands: [], size: 0.94 + at("size") * 0.1 };
  if (at("glasses") < 0.15) L.glasses = true;
  if (at("blush") < 0.25) L.blush = true;
  if (at("freckles") < 0.12) L.freckles = true;
  if (["short", "crop", "slick"].includes(L.hair) && at("beard") < 0.22) L.beard = true;
  const trade = TRADES.find(([re]) => re.test((role || "").toLowerCase()));
  const wear = trade ? trade[1] : pick(CASUAL, "casual");
  Object.assign(L, wear, { extras: [...(wear.extras || [])], hands: [...(wear.hands || [])] });
  if (L.extras.includes("jacket")) L.jacket = L.sleeve = Eng.shade(top, 0.45);
  if (L.hat === "beanie" && !L.hatColour) L.hatColour = pick(["#c2412f", "#2f5a88", "#3f7a4a", "#d4a032"], "hat");
  return L;
}

const known = new Map();
// The look for an agent: the cast's own, or one made up and kept.
function look(slug, colour, role) {
  if (CAST[slug]) return CAST[slug];
  const key = `${slug}|${colour}|${role}`;
  if (!known.has(key)) known.set(key, made(slug, colour, role));
  return known.get(key);
}

window.Cast = { CAST, look, made };
})();
