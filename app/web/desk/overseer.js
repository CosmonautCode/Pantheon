// The Overseer page: god tools. Each form says what happened, or why it was refused.
(() => {
"use strict";
const { esc } = Desk;
const STATS = ["health", "energy", "fullness", "mood", "social"];
const PRICE_KEYS = ["all", "wage", "meal", "drink", "treatment", "bread", "apple", "fish", "tea", "medicine", "parts", "book", "lantern", "toolkit", "flowers"];
const ITEMS = ["bread", "apple", "fish", "stew", "tea", "medicine", "flowers", "book", "parts", "lantern", "toolkit", "gift_box", "painting", "chair"];
const PLACES = ["market", "cafe", "clinic", "library", "workshop", "press", "town_hall", "watch_house", "farm", "port", "park", "square", "pond", "terminal"];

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
  const sims = await Desk.api("/api/overseer/sims");
  const [agents, inbox, world, kinds, eco] = await Promise.all([
    Desk.api("/api/agents"), Desk.api("/api/overseer/inbox"), Desk.api("/api/world?include_map=false"),
    Desk.api("/api/overseer/world_event_kinds"), Desk.api("/api/economy"),
  ]);
  const held = new Set(world.paused_agents || []);
  const factors = Object.entries(eco.price_factors || {}).map(([k, v]) => `${k} x${v}`).join(", ") || "all normal";
  el.innerHTML = `<h2>Overseer</h2>
    <p><button id="pause">pause world</button> <button id="resume">resume world</button> <button id="step">step one hour</button>
    <span class="muted">Treasury $£{eco.treasury}. Prices: ${esc(factors)}.</span></p>
    <div class="card2 sim"><h3>Simulation</h3>
      <p class="muted">This world: map <b>${esc(sims.maps.find((m) => m.key === sims.current_map)?.label || sims.current_map)}</b>, ${esc(world.time)}.
      Save it, load an earlier save, or start a new world. Starting new saves the current one first (autosave).</p>
      <div class="form-row"><input id="sv-name" placeholder="save name" maxlength="40" title="Name for this save"><button id="sv-save" title="Copy the whole world and every villager's memories into a save">save</button></div>
      <div class="form-row"><select id="sv-pick" title="Saved worlds, newest first">${sims.saves.map((s) => `<option value="${esc(s.name)}">${esc(s.name)} | ${esc(s.time)} | ${esc(s.map)}</option>`).join("") || "<option value=''>no saves yet</option>"}</select>
        <button id="sv-load" title="Replace the running world with this save (the clock pauses)">load</button></div>
      <div class="form-row"><select id="sv-map" title="The island for the new world">${sims.maps.map((m) => `<option value="${m.key}">${esc(m.label)}</option>`).join("")}</select>
        <input id="sv-seed" type="number" min="0" value="${Math.floor(Math.random() * 100000)}" title="Seed: the same seed gives the same weather and chances"><button id="sv-new" title="Start a fresh world with the same ten villagers and empty memories">start new</button></div>
      <p id="sv-note" class="done"></p></div>
    <div class="grid3">
    ${card("announce", "Announce to the island", "Everyone hears it: as the Overseer, a notice on the board, or a late edition of the paper.",
      `<div class="form-row"><select name="style">${opts(["overseer", "notice", "newspaper"], ["as the Overseer", "a notice on the board", "a late newspaper edition"])}</select></div>${msg("what everyone reads")}`)}
    ${card("tell", "Speak to one villager", "Through the Terminal, to one villager (or everyone).", `<div class="form-row">${who(agents)}</div>${msg("what you say")}`)}
    ${card("money", "Money in or out", "Pump cash into the economy or take them out, for everyone or one villager. Through the Treasury, or from nothing.",
      `<div class="form-row"><select name="dir">${opts(["give", "take"])}</select><input name="amount" type="number" min="1" max="1000" value="5" title="Amount in pounds"></div>
       <div class="form-row">${who(agents)}<label><input type="checkbox" name="treasury" style="width:auto"> via the Treasury</label></div>${msg()}`)}
    ${card("influence", "Influence people", "Raise or lower a need or the mood of everyone or one villager.",
      `<div class="form-row">${who(agents)}<select name="stat">${opts(STATS)}</select><input name="amount" type="number" min="-100" max="100" value="10"></div>${msg()}`)}
    ${card("thought", "Plant a thought", "A clear thought arrives in their mind, as their own. Use it gently.", `<div class="form-row">${who(agents)}</div>${msg("the thought")}`)}
    ${card("price", "Change prices", "1 is normal, 2 doubles, 0.5 halves. 'all' scales every price; 'wage' scales pay.",
      `<div class="form-row"><select name="key">${opts(PRICE_KEYS)}</select><input name="factor" type="number" step="0.1" min="0" max="20" value="1.5"></div>${msg()}`)}
    ${card("close", "Close or open a place", "Shut a place for some hours (0 opens it again).",
      `<div class="form-row"><select name="place">${opts(PLACES)}</select><input name="hours" type="number" min="0" max="240" value="6"></div>${msg()}`)}
    ${card("gift", "Send gifts", "Items appear with the villagers.",
      `<div class="form-row">${who(agents)}<select name="item">${opts(ITEMS)}</select><input name="count" type="number" min="1" max="10" value="1"></div>${msg()}`)}
    ${card("weather", "Set the weather", "Override the natural weather for some hours. It has real effects: mood, energy, walking, the boat, wear on buildings.",
      `<div class="form-row"><select name="kind">${opts(["clear", "cloudy", "fog", "rain", "storm", "heatwave"])}</select><input name="hours" type="number" min="1" max="72" value="6" title="Hours"></div>${msg()}`)}
    ${card("condition", "Set a building's condition", "0 is broken (it closes), 100 is perfect. Villagers see the real state and can repair with parts.",
      `<div class="form-row"><select name="place">${opts(PLACES)}</select><input name="value" type="number" min="0" max="100" value="40" title="Condition 0 to 100"></div>${msg()}`)}
    ${card("item", "Create an item", "Invent a new item. Set what it does to the one who uses it, and (for gifts or weapons) to someone it is used on. Tick 'sold at the harbour' and the trader brings it on the morning boat.",
      `<div class="form-row"><input name="name" placeholder="name, e.g. lucky charm" maxlength="40" required><input name="price" type="number" min="0" max="10000" value="10" title="Price in pounds"></div>
       <div class="form-row"><input name="about" placeholder="what it is (villagers read this)" maxlength="200"></div>
       <p class="muted">Effect on the user:</p><div class="form-row">${STATS.map((s) => `<input name="e_${s}" type="number" min="-100" max="100" placeholder="${s}" title="Change to the user's ${s}">`).join("")}</div>
       <p class="muted">Effect on someone it is used on (negative harms, and is judged as an attack):</p><div class="form-row">${STATS.map((s) => `<input name="t_${s}" type="number" min="-100" max="100" placeholder="${s}" title="Change to the target's ${s}">`).join("")}</div>
       <div class="form-row"><label title="Gone after one use"><input type="checkbox" name="consumed" checked style="width:auto"> used up</label><label title="The harbour trader sells it"><input type="checkbox" name="boat" checked style="width:auto"> sold at the harbour</label></div>${msg("announcement (optional)")}`)}
    ${card("event", "World event", "Something happens to the island, with real effects.",
      `<div class="form-row"><select name="kind">${opts(kinds)}</select></div>${msg("what everyone hears (optional)")}`)}
    ${card("appear", "Appear in the village", "You appear at a place and stay until you leave. Walk, speak and give from the World tab's 'You' panel.",
      `<div class="form-row"><select name="place">${opts(PLACES)}</select></div>${msg("what you say there (optional)")}`)}
    </div>
    <div class="grid2"><div class="card2"><h3>Pause one villager</h3>${Desk.table(agents, [["Villager", (a) => esc(a.name)], ["", (a) => `<button data-a="${a.slug}" data-held="${held.has(a.slug) ? 1 : 0}">${held.has(a.slug) ? "resume" : "pause"}</button>`]])}</div>
    <div class="card2"><h3>Inbox (typed at the Terminal)</h3>${Desk.table(inbox, [["When", (e) => Desk.time(e.round)], ["From", (e) => esc(e.actor)], ["Message", (e) => esc(e.data.line || e.text)]])}</div></div>`;
  const note = (t) => (el.querySelector("#sv-note").textContent = t);
  el.querySelector("#sv-save").onclick = async () => {
    try { const r = await Desk.post("/api/overseer/sims/save", { name: el.querySelector("#sv-name").value || `save-${world.round}` }); note(`saved as ${r.name}`); }
    catch (err) { note(err.detail || "could not save"); }
  };
  el.querySelector("#sv-load").onclick = async () => {
    const name = el.querySelector("#sv-pick").value;
    if (!name) return;
    note("loading..."); await Desk.post("/api/overseer/sims/load", { name }); location.reload();
  };
  let armed = false;
  el.querySelector("#sv-new").onclick = async (e) => {
    if (!armed) { armed = true; e.target.textContent = "click again to start new"; return; }
    note("starting a new world (the current one is autosaved)...");
    await Desk.post("/api/overseer/sims/new", { map: el.querySelector("#sv-map").value, seed: Number(el.querySelector("#sv-seed").value) });
    location.reload();
  };
  el.querySelector("#pause").onclick = () => Desk.post("/api/overseer/pause");
  el.querySelector("#resume").onclick = () => Desk.post("/api/overseer/resume");
  el.querySelector("#step").onclick = () => Desk.post("/api/overseer/step", { rounds: 1 });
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
