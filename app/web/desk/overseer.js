// The Overseer page: god tools. Each form says what happened, or why it was refused.
(() => {
"use strict";
const { esc } = Desk;
const STATS = ["health", "energy", "fullness", "mood", "social"];
const PRICE_KEYS = ["all", "wage", "meal", "drink", "treatment", "bread", "apple", "fish", "tea", "medicine", "parts", "book", "lantern", "toolkit", "flowers"];
const ITEMS = ["bread", "apple", "fish", "stew", "tea", "medicine", "flowers", "book", "parts", "lantern", "toolkit", "gift_box", "painting", "chair"];
const PLACES = ["market", "cafe", "clinic", "library", "workshop", "press", "town_hall", "watch_house", "farm", "port", "park", "square", "pond", "terminal"];

let seenInbox = 0; // the newest message shown so far; later ones are marked new

const opts = (values, labels) => values.map((v, i) => `<option value="${esc(v)}">${esc(labels ? labels[i] : v)}</option>`).join("");
const who = (agents, everyone = true) => `<select name="agent">${everyone ? '<option value="">everyone</option>' : ""}${agents.map((a) => `<option value="${a.slug}">${esc(a.name)}</option>`).join("")}</select>`;
const msg = (ph = "message they read (optional: a plain default is used)") => `<textarea name="message" rows="2" maxlength="600" placeholder="${ph}"></textarea>`;

function card(id, title, help, body) {
  return `<form class="card2" data-form="${id}"><h3>${title}</h3><p class="muted">${help}</p>${body}
    <div class="form-row"><span class="done"></span><button type="submit">${title.split(" ")[0]}</button></div></form>`;
}

const SEND = {
  announce: (f) => ["/api/overseer/god", { action: "announce", message: f.message, style: f.style }],
  tell: (f) => ["/api/overseer/message", { agent: f.agent || null, text: f.message }],
  money: (f) => ["/api/overseer/god", { action: "money", agent: f.agent, amount: Number(f.amount) * (f.dir === "take" ? -1 : 1), treasury: f.treasury === "on", message: f.message }],
  influence: (f) => ["/api/overseer/god", { action: "influence", agent: f.agent, stat: f.stat, amount: Number(f.amount), message: f.message }],
  thought: (f) => ["/api/overseer/god", { action: "thought", agent: f.agent, message: f.message }],
  price: (f) => ["/api/overseer/god", { action: "set_price", key: f.key, factor: Number(f.factor), message: f.message }],
  close: (f) => ["/api/overseer/god", { action: "close_place", place: f.place, hours: Number(f.hours), message: f.message }],
  gift: (f) => ["/api/overseer/god", { action: "gift", agent: f.agent, item: f.item, count: Number(f.count), message: f.message }],
  event: (f) => ["/api/overseer/world_event", { kind: f.kind, text: f.message }],
  appear: (f) => ["/api/overseer/appear", { place: f.place, text: f.message }],
  weather: (f) => ["/api/overseer/god", { action: "set_weather", key: f.kind, hours: Number(f.hours), message: f.message }],
  condition: (f) => ["/api/overseer/god", { action: "set_condition", place: f.place, amount: Number(f.value), message: f.message }],
  item: (f) => {
    const pick = (prefix) => Object.fromEntries(STATS.map((s) => [s, Number(f[prefix + s] || 0)]).filter(([, v]) => v));
    return ["/api/overseer/god", { action: "create_item", name: f.name, price: Number(f.price), about: f.about,
      effects: pick("e_"), target_effects: pick("t_"), consumed: f.consumed === "on", boat: f.boat === "on", message: f.message }];
  },
};

Desk.register("Overseer", async (el) => {
  const [agents, inbox, world, kinds, eco] = await Promise.all([
    Desk.api("/api/agents"), Desk.api("/api/overseer/inbox"), Desk.api("/api/world?include_map=false"),
    Desk.api("/api/overseer/world_event_kinds"), Desk.api("/api/economy"),
  ]);
  const held = new Set(world.paused_agents || []);
  Desk.people(agents);
  const letters = [...inbox].sort((x, y) => (y.id || 0) - (x.id || 0)); // newest first
  const seen = seenInbox, fresh = letters.filter((e) => (e.id || 0) > seen).length;
  const factors = Object.entries(eco.price_factors || {}).map(([k, v]) => `${k} x${v}`).join(", ") || "all normal";
  el.innerHTML = `<h2>Overseer</h2>
    <div class="o-head"><span class="badge ${world.paused ? "fail" : "pass"}">${world.paused ? "World paused" : "World running"}</span>
      <button id="pause-toggle" class="primary">${world.paused ? "Resume the world" : "Pause the world"}</button>
      <span class="muted">Treasury £${eco.treasury} | Prices: ${esc(factors)}</span></div>
    <p class="muted">Shape the island from above. Saving and loading are in the Esc menu.</p>
    <h3 class="section">Speak <span class="muted">Words reach the villagers.</span></h3>
    <div class="grid3">
    ${card("announce", "Announce to the island", "Everyone hears it: as the Overseer, a notice on the board, or a late edition of the paper.",
      `<div class="form-row"><select name="style">${opts(["overseer", "notice", "newspaper"], ["as the Overseer", "a notice on the board", "a late newspaper edition"])}</select></div>${msg("what everyone reads")}`)}
    ${card("tell", "Speak to one villager", "Through the Terminal, to one villager (or everyone).", `<div class="form-row">${who(agents)}</div>${msg("what you say")}`)}
    ${card("thought", "Plant a thought", "A clear thought arrives in their mind, as their own. Use it gently.", `<div class="form-row">${who(agents)}</div>${msg("the thought")}`)}
    </div>
    <h3 class="section">People <span class="muted">Change what villagers have and feel.</span></h3>
    <div class="grid3">
    ${card("money", "Money in or out", "Pump cash into the economy or take them out, for everyone or one villager. Through the Treasury, or from nothing.",
      `<div class="form-row"><select name="dir">${opts(["give", "take"])}</select><input name="amount" type="number" min="1" max="1000" value="5" title="Amount in pounds"></div>
       <div class="form-row">${who(agents)}<label><input type="checkbox" name="treasury" style="width:auto"> via the Treasury</label></div>${msg()}`)}
    ${card("influence", "Influence people", "Raise or lower a need or the mood of everyone or one villager.",
      `<div class="form-row">${who(agents)}<select name="stat">${opts(STATS)}</select><input name="amount" type="number" min="-100" max="100" value="10"></div>${msg()}`)}
    ${card("gift", "Send gifts", "Items appear with the villagers.",
      `<div class="form-row">${who(agents)}<select name="item">${opts(ITEMS)}</select><input name="count" type="number" min="1" max="10" value="1"></div>${msg()}`)}
    </div>
    <h3 class="section">World <span class="muted">Change the island itself.</span></h3>
    <div class="grid3">
    ${card("weather", "Set the weather", "Override the natural weather for some hours. It has real effects: mood, energy, walking, the boat, wear on buildings.",
      `<div class="form-row"><select name="kind">${opts(["clear", "cloudy", "fog", "rain", "storm", "heatwave"])}</select><input name="hours" type="number" min="1" max="72" value="6" title="Hours"></div>${msg()}`)}
    ${card("event", "World event", "Something happens to the island, with real effects.",
      `<div class="form-row"><select name="kind">${opts(kinds)}</select></div>${msg("what everyone hears (optional)")}`)}
    ${card("price", "Change prices", "1 is normal, 2 doubles, 0.5 halves. 'all' scales every price; 'wage' scales pay.",
      `<div class="form-row"><select name="key">${opts(PRICE_KEYS)}</select><input name="factor" type="number" step="0.1" min="0" max="20" value="1.5"></div>${msg()}`)}
    ${card("close", "Close or open a place", "Shut a place for some hours (0 opens it again).",
      `<div class="form-row"><select name="place">${opts(PLACES)}</select><input name="hours" type="number" min="0" max="240" value="6"></div>${msg()}`)}
    ${card("condition", "Set a building's condition", "0 is broken (it closes), 100 is perfect. Villagers see the real state and can repair with parts.",
      `<div class="form-row"><select name="place">${opts(PLACES)}</select><input name="value" type="number" min="0" max="100" value="40" title="Condition 0 to 100"></div>${msg()}`)}
    </div>
    <h3 class="section">You <span class="muted">Walk among them.</span></h3>
    <div class="grid3">
    ${card("appear", "Appear in the village", "You appear at a place and stay until you leave. Walk, speak and give from the World tab's 'You' panel.",
      `<div class="form-row"><select name="place">${opts(PLACES)}</select></div>${msg("what you say there (optional)")}`)}

    </div>
    <div class="grid2"><div class="card2"><h3>Pause one villager</h3>${Desk.table(agents, [["Villager", (a) => Desk.who(a.slug, true)], ["", (a) => `<button data-a="${a.slug}" data-held="${held.has(a.slug) ? 1 : 0}">${held.has(a.slug) ? "resume" : "pause"}</button>`]])}</div>
    <div class="card2"><h3>Inbox <span class="muted">(typed at the Terminal)</span>${fresh ? ` <span class="badge pass">${fresh} new</span>` : ""}</h3>
      ${Desk.table(letters, [["When", (e) => Desk.time(e.round)], ["From", (e) => Desk.who(e.actor)], ["Message", (e) => `${e.id > seen ? '<span class="tag live">new</span> ' : ""}${esc(e.data?.line || e.text)}`]], null, "No messages yet.")}</div></div>`;
  seenInbox = Math.max(seenInbox, ...letters.map((e) => e.id || 0));
  el.querySelector("#pause-toggle").onclick = async () => { await Desk.post(`/api/overseer/${world.paused ? "resume" : "pause"}`); Desk.show("Overseer"); };
  el.querySelectorAll("form[data-form]").forEach((form) => (form.onsubmit = async (e) => {
    e.preventDefault();
    const fields = Object.fromEntries(new FormData(form).entries());
    const [path, body] = SEND[form.dataset.form](fields);
    const note = form.querySelector(".done");
    try { await Desk.post(path, body); note.textContent = "done"; note.style.color = ""; }
    catch (err) { note.textContent = String(err.detail || "refused"); note.style.color = "var(--warn)"; }
  }));
  el.querySelectorAll("[data-a]").forEach((b) => (b.onclick = async () => {
    await Desk.post(`/api/overseer/agents/${b.dataset.a}/${b.dataset.held === "1" ? "resume" : "pause"}`);
    Desk.show("Overseer");
  }));
});
})();
