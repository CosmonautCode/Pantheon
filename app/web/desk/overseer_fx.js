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
const WEATHER = ["clear", "cloudy", "fog", "rain", "storm", "heatwave"];

const GROUPS = {
  Voice: { colour: "#7cc4ff", about: "Words from above" },
  Mortals: { colour: "#ff8fbf", about: "What they have and feel" },
  Fate: { colour: "#f2c464", about: "The island itself" },
  Avatar: { colour: "#c2a8ff", about: "Walk among them" },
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
};
const icon = (id, size = 26) => `<svg class="os-ico" viewBox="0 0 24 24" width="${size}" height="${size}"><path d="${ICONS[id]}"/></svg>`;

// Field kinds: who (villager chips, maybe "everyone"), place chips, choice chips, slider, toggle, text.
const f = {
  who: (everyone = true) => ({ kind: "who", name: "agent", label: "Target", everyone }),
  place: (label = "Where") => ({ kind: "choice", name: "place", label, values: PLACES, labels: PLACES.map((p) => (p === "terminal" ? "statue" : p.replace(/_/g, " "))) }),
  choice: (name, label, values, labels) => ({ kind: "choice", name, label, values, labels }),
  slider: (name, label, min, max, value, step = 1, unit = "") => ({ kind: "slider", name, label, min, max, value, step, unit }),
  toggle: (name, label) => ({ kind: "toggle", name, label }),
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
  { id: "weather", group: "Fate", name: "The sky", cast: "Command the sky", about: "Override the weather for some hours. It changes mood, energy, walking, the boat and wear on buildings.",
    fields: [f.choice("kind", "Weather", WEATHER), f.slider("hours", "Hours", 1, 72, 6), f.text()] },
  { id: "event", group: "Fate", name: "Omen", cast: "Unleash", about: "Something happens to the island, with real effects.",
    fields: [{ kind: "choice", name: "kind", label: "Event", values: "kinds" }, f.text("what everyone hears (optional)")] },
  { id: "price", group: "Fate", name: "Prices", cast: "Decree", about: "1 is normal, 2 doubles, 0.5 halves. 'all' scales every price; 'wage' scales pay.",
    fields: [f.choice("key", "Price", PRICE_KEYS), f.slider("factor", "Factor", 0, 10, 1.5, 0.1, "x"), f.text()] },
  { id: "close", group: "Fate", name: "Seal a place", cast: (f) => (Number(f.hours) === 0 ? "Unseal" : "Seal"), about: "Shut a place for some hours. 0 opens it again.",
    fields: [f.place(), f.slider("hours", "Hours", 0, 240, 6), f.text()] },
  { id: "condition", group: "Fate", name: "Ruin or restore", cast: (f) => (Number(f.value) < 50 ? "Ruin" : "Restore"), about: "0 is broken (it closes), 100 is perfect. Villagers see the real state and can repair it with parts.",
    fields: [f.place("Building"), f.slider("value", "Condition", 0, 100, 40), f.text()] },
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
  const values = x.values === "kinds" ? ctx.kinds : x.values;
  return `<div class="os-field">${head()}<div class="os-chips">${values.map((v, i) => chip(x.name, v, esc(x.labels ? x.labels[i] : String(v).replace(/_/g, " ")), !i)).join("")}</div></div>`;
}

// The cast button's word: fixed, or chosen by the form's values (bless or curse, seal or unseal).
const castWord = (e, fields = {}) => (typeof e.cast === "function" ? e.cast(fields) : e.cast);

Desk.overseerFx = { GROUPS, EFFECTS, icon, field, castWord };
})();
