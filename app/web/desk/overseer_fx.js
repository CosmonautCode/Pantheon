// The Overseer's effects (plan 20): each one a tile in the effects menu, with an icon, a group
// and its fields. Fields are chips (radio buttons), sliders, toggles and a message, so the form
// still sends the same names the SEND table in overseer.js reads.
(() => {
"use strict";
const { esc } = Desk;
const STATS = ["health", "energy", "fullness", "mood", "social"];
const PRICE_KEYS = ["all", "wage", "meal", "drink", "treatment", "bread", "apple", "fish", "tea", "medicine", "parts", "book", "lantern", "toolkit", "flowers"];
const ITEMS = ["bread", "apple", "fish", "stew", "tea", "medicine", "flowers", "book", "parts", "lantern", "toolkit", "gift_box", "painting", "chair"];
const PLACES = ["market", "cafe", "clinic", "library", "workshop", "press", "town_hall", "watch_house", "farm", "port", "park", "square", "pond", "terminal"];
// Doc 35: the buildings that can burn (open places do not).
// Plan 37: the places a villager can work (shift.JOBS), and "none" to take a job away.
const JOB_PLACES = ["none", "cafe", "tavern", "market", "farm", "olive_grove", "port", "workshop", "clinic", "library", "watch_house", "graveyard", "press", "bank", "town_hall", "park", "black_market"];
const BUILDINGS = ["cafe", "tavern", "library", "workshop", "press", "town_hall", "watch_house", "clinic", "bank", "black_market", "home_1", "home_2", "home_3"];
const WEATHER = ["clear", "cloudy", "fog", "rain", "storm", "heatwave", "snow"];

const GROUPS = {
  Voice: { colour: "#7cc4ff", about: "Words from above" },
  Mortals: { colour: "#ff8fbf", about: "What they have and feel" },
  Fate: { colour: "#f2c464", about: "The island itself" },
  Avatar: { colour: "#c2a8ff", about: "Walk among them" },
  Disasters: { colour: "#ff8a5c", about: "Fire, and worse (doc 35)" },
};

// 24 x 24 line icons, drawn with the group's colour.
const ICONS = {
  announce: "M3 10v4h4l6 4V6l-6 4H3z M16.5 9a4 4 0 0 1 0 6 M19 6.5a7.5 7.5 0 0 1 0 11",
  tell: "M4 5h16v11H10l-5 4v-4H4z M8 10h8 M8 13h5",
  thought: "M9 18h6 M10 21h4 M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z",
  money: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z M14.5 8.6a2.4 2.4 0 0 0-4.6 1c0 2.7-.9 4.6-1.9 6h7.5 M8.5 12.5h5",
  influence: "M12 20s-7.5-4.6-7.5-10.2A4.2 4.2 0 0 1 12 7.4a4.2 4.2 0 0 1 7.5 2.4C19.5 15.4 12 20 12 20z M7 12h3l1.5-2.5 2 5 1.5-2.5h2",
  gift: "M4 11h16v9H4z M3 7.5h18V11H3z M12 7.5V20 M12 7.5c-1.5-4-6-3.8-5.4-.8 M12 7.5c1.5-4 6-3.8 5.4-.8",
  weather: "M7 19h10a4 4 0 0 0 .6-8A6 6 0 0 0 6 12.4 3.3 3.3 0 0 0 7 19z M15 4.5v1.5 M19.5 6.5l-1 1 M21 11h-1.5",
  event: "M13 2 4 14h7l-1 8 9-12h-7z",
  price: "M3 12.5 12 3.5h8.5V12L11.5 21z M16 8h.01",
  close: "M6 11h12v9.5H6z M8.5 11V8a3.5 3.5 0 0 1 7 0v3 M12 14.5v2.5",
  condition: "M14.5 5.5a4 4 0 0 0 4.8 5.2L11 19a2.1 2.1 0 0 1-3-3l8.3-8.3 M14.5 5.5 17 3",
  appear: "M12 2.5l2.4 6.6 7 .3-5.5 4.4 1.9 6.8L12 16.7l-5.8 3.9 1.9-6.8L2.6 9.4l7-.3z",
  fire: "M12 21c-4 0-6.5-2.6-6.5-6 0-3.6 3-5.6 4-9 1.8 1.6 2.4 3.4 2.2 5 1.2-.6 2-1.8 2.3-3.2 1.7 1.8 2.5 4.2 2.5 7.2 0 3.4-2.5 6-4.5 6z M12 21c-1.4 0-2.5-1.1-2.5-2.6 0-1.6 1.2-2.4 2.5-4 1.3 1.6 2.5 2.4 2.5 4 0 1.5-1.1 2.6-2.5 2.6z",
  putout: "M7 4h10l-1.5 4h-7z M8.5 8 6 20h12L15.5 8 M10 12.5c1 1 3 1 4 0 M9.5 16c1.5 1 3.5 1 5 0",
  aid: "M3 9h18 M12 9v3 M8 12h8l2 4H6z M6 16l-1 3 M18 16l1 3 M5 9l-1-3 M19 9l1-3",
  recall: "M4 12h12 M10 6l-6 6 6 6 M20 5v14",
  build: "M3 21h18 M5 21V10l7-5 7 5v11 M9 21v-6h6v6 M3 10h4 M17 10h4",
  destroy: "M4 20h16 M6 20l2-8 3 2 2-6 3 4 2 8 M9 6l1-2 M15 5l1-2 M12 4V2",
  outbreak: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z M8.5 10h.01 M15.5 10h.01 M8 15.5c2.5-1.5 5.5-1.5 8 0",
  cure: "M10 3h4v7h7v4h-7v7h-4v-7H3v-4h7z",
  summon: "M3 16h18l-2.5 4h-13z M12 16V4 M12 5l6 8h-6 M12 8l-4 5h4",
  revive: "M12 21v-9 M12 12c-4 0-6-2.5-6-6 4 0 6 2.5 6 6z M12 12c4 0 6-2.5 6-6-4 0-6 2.5-6 6z M6 21h12",
  remove: "M7 21V9a5 5 0 0 1 10 0v12z M4 21h16 M10 12l4 4 M14 12l-4 4",
  job: "M3 8h18v12H3z M9 8V5.5h6V8 M3 13h18 M10.5 13v2h3v-2",
};
const icon = (id, size = 26) => `<svg class="os-ico" viewBox="0 0 24 24" width="${size}" height="${size}"><path d="${ICONS[id]}"/></svg>`;

// Field kinds: who (villager chips, maybe "everyone"), place chips, choice chips, slider, toggle, text.
const f = {
  who: (everyone = true) => ({ kind: "who", name: "agent", label: "Target", everyone }),
  place: (label = "Where") => ({ kind: "choice", name: "place", label, values: PLACES, labels: PLACES.map((p) => (p === "terminal" ? "statue" : p.replace(/_/g, " "))) }),
  choice: (name, label, values, labels) => ({ kind: "choice", name, label, values, labels }),
  slider: (name, label, min, max, value, step = 1, unit = "") => ({ kind: "slider", name, label, min, max, value, step, unit }),
  toggle: (name, label) => ({ kind: "toggle", name, label }),
  someone: (from, label, none) => ({ kind: "someone", name: "agent", label, from, none }),
  text: (ph = "message they read (optional: a plain default is used)") => ({ kind: "text", name: "message", label: "Message", ph }),
};

const EFFECTS = [
  { id: "announce", group: "Voice", name: "Proclaim", cast: "Proclaim", about: "Everyone hears it: through the statue of Themis, a notice on the board, or a late edition of the paper.",
    fields: [f.choice("style", "Voice", ["overseer", "notice", "newspaper"], ["through the statue", "notice on the board", "late newspaper"]), f.text("what everyone reads")] },
  { id: "tell", group: "Voice", name: "Whisper", cast: "Whisper", about: "Speak in one villager's mind, or through the statue of Themis to everyone.", fields: [f.who(), f.text("what you say")] },
  { id: "thought", group: "Voice", name: "Inspire", cast: "Inspire", about: "A clear thought arrives in their mind, as their own. Use it gently.", fields: [f.who(), f.text("the thought")] },
  { id: "money", group: "Mortals", name: "Fortune", cast: (f) => (f.dir === "take" ? "Exact tribute" : "Grant fortune"), about: "Pump cash into the economy or take it out, through the Treasury or from nothing.",
    fields: [f.choice("dir", "Direction", ["give", "take"]), f.slider("amount", "Amount", 1, 500, 5, 1, "€"), f.who(), f.toggle("treasury", "via the Treasury"), f.text()] },
  { id: "influence", group: "Mortals", name: "Bless or curse", cast: (f) => (Number(f.amount) < 0 ? "Curse" : "Bless"), about: "Raise or lower a need or the mood of one villager or everyone.",
    fields: [f.choice("stat", "Need", STATS), f.slider("amount", "Strength", -100, 100, 10), f.who(), f.text()] },
  { id: "gift", group: "Mortals", name: "Offerings", cast: "Bestow", about: "Items appear with the villagers.",
    fields: [f.choice("item", "Item", ITEMS, ITEMS.map((i) => i.replace(/_/g, " "))), f.slider("count", "How many", 1, 10, 1), f.who(), f.text()] },
  { id: "summon", group: "Mortals", name: "Bring in", cast: "Bring in", about: "A villager who is not in this simulation arrives by boat: one you left out at the start, one of your own from the library, or one you took out. It works at any time, also after everyone has died.",
    fields: [f.someone("newcomers", "Who arrives", "Everyone in the library is already here.")] },
  { id: "revive", group: "Mortals", name: "Revive", cast: "Revive", about: "A dead villager walks out of the Graveyard, alive, with what they had.",
    fields: [f.someone("dead", "Who lives again", "Nobody has died.")] },
  { id: "remove", group: "Mortals", name: "Take away", cast: "Take away", about: "Remove a villager from the simulation, or clear away the dead. Their body and their box go at once, and their cash goes to the Treasury. Bring in can return them later.",
    fields: [f.someone("anyone", "Who goes", "Nobody is here."), f.text()] },
  { id: "job", group: "Mortals", name: "Give a job", cast: (f) => (f.place === "none" ? "Dismiss" : "Assign"), about: "Put a villager to work at a place. They keep it if nobody does, or join its staff if someone does. 'no job' ends their job, and a place they kept falls vacant.",
    fields: [f.who(false), f.choice("place", "Workplace", JOB_PLACES, JOB_PLACES.map((p) => (p === "none" ? "no job" : p.replace(/_/g, " ")))), f.text()] },
  { id: "weather", group: "Fate", name: "The sky", cast: "Command the sky", about: "Override the weather for some hours. It changes mood, energy, walking, the boat and wear on buildings.",
    fields: [f.choice("kind", "Weather", WEATHER), f.slider("hours", "Hours", 1, 72, 6), f.text()] },
  { id: "event", group: "Fate", name: "Omen", cast: "Unleash", about: "Something happens to the island, with real effects.",
    fields: [{ kind: "choice", name: "kind", label: "Event", values: "kinds" }, f.text("what everyone hears (optional)")] },
  { id: "price", group: "Fate", name: "Prices", cast: "Decree", about: "1 is normal, 2 doubles, 0.5 halves. 'all' scales every price; 'wage' scales pay.",
    fields: [f.choice("key", "Price", PRICE_KEYS), f.slider("factor", "Factor", 0, 10, 1.5, 0.1, "x"), f.text()] },
  { id: "close", group: "Fate", name: "Seal a place", cast: (f) => (Number(f.hours) === 0 ? "Unseal" : "Seal"), about: "Shut a place for some hours. 0 opens it again.",
    fields: [f.place(), f.slider("hours", "Hours", 0, 240, 6), f.text()] },
  { id: "condition", group: "Fate", name: "Ruin or restore", cast: (f) => (Number(f.value) < 50 ? "Ruin" : "Restore"), about: "0 is destroyed (only a rebuild brings it back), below 10 it is closed, 100 is perfect. Villagers see the real state and can repair it with parts.",
    fields: [f.place("Building"), f.slider("value", "Condition", 0, 100, 40), f.text()] },
  { id: "fire", group: "Disasters", name: "Kindle", cast: "Set alight", about: "Start a fire in a building. It grows each hour, can spread to buildings close by, and burns the building down unless villagers douse it with buckets.",
    fields: [{ kind: "choice", name: "place", label: "Building", values: BUILDINGS, labels: BUILDINGS.map((p) => p.replace(/_/g, " ")) }, f.slider("amount", "Fire", 5, 100, 30), f.text()] },
  { id: "putout", group: "Disasters", name: "Quench", cast: "Put out", about: "Put out one fire, or every fire on the island at once.",
    fields: [{ kind: "choice", name: "place", label: "Which fire", values: ["all", ...BUILDINGS], labels: ["every fire", ...BUILDINGS.map((p) => p.replace(/_/g, " "))] }, f.text()] },
  { id: "aid", group: "Disasters", name: "Mainland aid", cast: "Send", about: "A helicopter brings aid at once, free: medics, firefighters, a food crate or soldiers. The governor is told at once, commands them and can send them away. Without a Helipad it lands on the Square.",
    fields: [f.choice("key", "Aid", ["medics", "firefighters", "food", "soldiers"]), f.text()] },
  { id: "recall", group: "Disasters", name: "Recall aid", cast: "Recall", about: "The Mainland's people fly home at once.", fields: [f.text()] },
  { id: "build", group: "Disasters", name: "Raise", cast: "Place on the map", about: "Spawn a building: any kind the island lacks, or a new house. Its outline follows your mouse on the map, green where it can stand; click to raise it there, right-click or Esc to cancel. A ruin is made whole where it stands. The world must be on its own copy of a map.",
    fields: [{ kind: "choice", name: "place", label: "What", values: "buildable" }, f.text()] },
  { id: "destroy", group: "Disasters", name: "Ruin", cast: "Destroy", about: "A building falls to rubble (condition 0). Only a rebuild brings it back.",
    fields: [{ kind: "choice", name: "place", label: "Building", values: BUILDINGS, labels: BUILDINGS.map((p) => p.replace(/_/g, " ")) }, f.text()] },
  { id: "outbreak", group: "Disasters", name: "Outbreak", cast: "Unleash", about: "Patient zero is bitten and turns within the hour. Zombies follow noise and bite. There is no cure but yours. A short, brutal run.",
    fields: [f.who(true), f.text()] },
  { id: "cure", group: "Disasters", name: "Cure", cast: "Cure", about: "The outbreak ends: every zombie and every infected villager is themselves again. The dead stay dead.", fields: [f.text()] },
  { id: "appear", group: "Avatar", name: "Descend", cast: "Descend", about: "You appear at a place and stay until you leave. Walk, speak and give from the World tab's You panel.",
    fields: [f.place(), f.text("what you say there (optional)")] },
];

const chip = (name, value, label, on, extra = "") => `<label class="os-chip"${extra}><input type="radio" name="${esc(name)}" value="${esc(value)}"${on ? " checked" : ""}><span>${label}</span></label>`;

function field(x, ctx) {
  const head = (right = "") => `<div class="os-label"><span>${esc(x.label)}</span>${right}</div>`;
  if (x.kind === "text") return `<div class="os-field">${head()}<textarea name="message" rows="1" maxlength="600" placeholder="${esc(x.ph)}"></textarea></div>`;
  if (x.kind === "toggle") return `<label class="os-toggle"><input type="checkbox" name="${x.name}"><i></i>${esc(x.label)}</label>`;
  if (x.kind === "slider") {
    return `<div class="os-field">${head(`<b class="os-val" data-unit="${esc(x.unit)}">${x.unit === "€" ? "€" : ""}${x.value}${x.unit === "x" ? "x" : ""}</b>`)}
      <input class="os-slider" type="range" name="${x.name}" min="${x.min}" max="${x.max}" step="${x.step}" value="${x.value}"></div>`;
  }
  if (x.kind === "who") {
    const chips = (x.everyone ? [chip("agent", "", "Everyone", true)] : []).concat(ctx.agents.map((a, i) =>
      chip("agent", a.slug, `<i class="sw" style="background:${esc(a.colour)}"></i>${esc(a.name.split(" ")[0])}`, !x.everyone && !i, ` title="${esc(a.name)}"`)));
    return `<div class="os-field">${head()}<div class="os-chips">${chips.join("")}</div></div>`;
  }
  if (x.kind === "someone") {  // a list that changes: newcomers, the dead, or anyone (the dead first)
    const dead = ctx.dead || [], gone = new Set(dead.map((d) => d.slug));
    const list = x.from === "newcomers" ? ctx.newcomers || [] : x.from === "dead" ? dead
      : [...dead, ...ctx.agents.filter((a) => !gone.has(a.slug) && a.slug !== "player")];
    if (!list.length) return `<div class="os-field">${head()}<p class="muted">${esc(x.none)}</p></div>`;
    const all = x.from === "anyone" && dead.length ? [chip("agent", "", `All the dead (${dead.length})`, true)] : [];
    const chips = all.concat(list.map((a, i) => chip("agent", a.slug, `${esc(a.name.split(" ")[0])}${x.from === "anyone" && gone.has(a.slug) ? " (dead)" : ""}`,
      !all.length && !i, ` title="${esc(a.name)}${a.role ? `, ${esc(a.role)}` : ""}"`)));
    return `<div class="os-field">${head()}<div class="os-chips">${chips.join("")}</div></div>`;
  }
  if (x.values === "buildable") {  // doc 35: the kinds the island can raise now, from the server
    const list = ctx.buildable || [];
    if (!list.length) return `<div class="os-field">${head()}<p class="muted">Every kind of building already stands.</p></div>`;
    return `<div class="os-field">${head()}<div class="os-chips">${list.map((b, i) => chip(x.name, b.key, esc(b.rebuild ? `${b.name} (rebuild)` : b.name.replace(/^the /, "")), !i)).join("")}</div></div>`;
  }
  const values = x.values === "kinds" ? ctx.kinds : x.values;
  return `<div class="os-field">${head()}<div class="os-chips">${values.map((v, i) => chip(x.name, v, esc(x.labels ? x.labels[i] : String(v).replace(/_/g, " ")), !i)).join("")}</div></div>`;
}

// The cast button's word: fixed, or chosen by the form's values (bless or curse, seal or unseal).
const castWord = (e, fields = {}) => (typeof e.cast === "function" ? e.cast(fields) : e.cast);

Desk.overseerFx = { GROUPS, EFFECTS, icon, field, castWord };
})();
