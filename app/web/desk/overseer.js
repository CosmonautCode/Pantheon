// The Overseer page (plans 20 and 21): a game-style effects menu over an ASCII Lady Justice
// whose camera swings slowly right and left. Left, the effects as tiles grouped by kind; centre,
// the chosen effect: pick a target, set the strength, cast (she flares); right, the inbox and the
// pause list. The page fits the window. Each cast says what happened, or why it was refused.
(() => {
"use strict";
const { esc } = Desk;

let seenInbox = 0; // the newest message shown so far; later ones are marked new
let chosen = "announce", side = "Inbox";
const CHANGES_WHO = new Set(["summon", "revive", "remove", "influence"]); // these change who can be picked: draw the page again
const casts = []; // this session's casts, newest first
let justice = null; // the backdrop, made on first use (Statue.engine, menu/statue.js)

// She turns from her right to her left and back over 50 s, never round behind her.
function backdrop() {
  if (!justice && window.Statue?.engine && window.JusticeModel) {
    justice = Statue.engine(JusticeModel, {
      path: (t) => ({ at: [0, 0.8, 0], dist: 1.75, fl: 2.35, fade: 1, angle: 34 * Math.sin((t / 50) * 2 * Math.PI),
        lift: 7 + 3 * Math.sin((t / 37) * 2 * Math.PI) }),
      centre: [0, 0.68, 0], radius: 0.78, floor: null, key: [0.45, 0.55, 0.7], haze: 0.05, fps: 15,
      background: "#04080b", colours: [[18, 44, 58], [200, 240, 255]], // the main menu's blue
    });
  }
  return justice;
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
  summon: (f) => ["/api/overseer/newcomer", { slug: f.agent }],
  revive: (f) => ["/api/overseer/revive", { slug: f.agent }],
  remove: (f) => ["/api/overseer/god", { action: "remove_villager", agent: f.agent || null, message: f.message }],
  job: (f) => ["/api/overseer/god", { action: "set_job", agent: f.agent, place: f.place, message: f.message }],
  weather: (f) => ["/api/overseer/god", { action: "set_weather", key: f.kind, hours: Number(f.hours), message: f.message }],
  condition: (f) => ["/api/overseer/god", { action: "set_condition", place: f.place, amount: Number(f.value), message: f.message }],
  fire: (f) => ["/api/overseer/god", { action: "start_fire", place: f.place, amount: Number(f.amount), message: f.message }],
  putout: (f) => ["/api/overseer/god", { action: "put_out_fire", place: f.place, message: f.message }],
  aid: (f) => ["/api/overseer/god", { action: "send_aid", key: f.key, message: f.message }],
  recall: (f) => ["/api/overseer/god", { action: "recall_aid", message: f.message }],
  build: (f) => ["/api/overseer/god", { action: "build_now", place: f.place, message: f.message }],  // a ruin, rebuilt where it stands
  destroy: (f) => ["/api/overseer/god", { action: "destroy", place: f.place, message: f.message }],
  outbreak: (f) => ["/api/overseer/god", { action: "outbreak", agent: f.agent || null, message: f.message }],
  cure: (f) => ["/api/overseer/god", { action: "cure_outbreak", message: f.message }],
  item: (f) => {
    const pick = (prefix) => Object.fromEntries(["health", "energy", "fullness", "mood", "social"].map((s) => [s, Number(f[prefix + s] || 0)]).filter(([, v]) => v));
    return ["/api/overseer/god", { action: "create_item", name: f.name, price: Number(f.price), about: f.about,
      effects: pick("e_"), target_effects: pick("t_"), consumed: f.consumed === "on", boat: f.boat === "on", message: f.message }];
  },
};

function grimoire(fx) {
  return Object.entries(fx.GROUPS).map(([g, info]) => `<div class="os-group" style="--c:${info.colour}">
    <div class="os-group-head"><b>${g}</b><span>${esc(info.about)}</span></div><div class="os-tiles">
    ${fx.EFFECTS.filter((e) => e.group === g).map((e) => `<button class="os-tile${e.id === chosen ? " on" : ""}" data-fx="${e.id}" title="${esc(e.about)}">
      ${fx.icon(e.id)}<span>${esc(e.name)}</span></button>`).join("")}</div></div>`).join("");
}

function castPanel(fx, ctx) {
  const e = fx.EFFECTS.find((x) => x.id === chosen), c = fx.GROUPS[e.group].colour;
  const log = casts.slice(0, 6).map((k) => `<li class="${k.ok ? "ok" : "bad"}"><b>${esc(k.name)}</b> ${esc(k.note)}<span>${esc(k.when)}</span></li>`).join("");
  return `<form class="os-form" data-form="${e.id}" style="--c:${c}">
    <div class="os-cast-head">${fx.icon(e.id, 40)}<div><span class="os-kicker">${esc(e.group)}</span><h3>${esc(e.name)}</h3><p>${esc(e.about)}</p></div></div>
    <div class="fit-scroll os-fields">${e.fields.map((x) => fx.field(x, ctx)).join("")}
      ${log ? `<div class="os-log"><div class="os-label"><span>Recent casts</span></div><ul>${log}</ul></div>` : ""}</div>
    <div class="os-foot"><span class="done"></span><button type="submit" class="os-go">${esc(fx.castWord(e))}</button></div></form>`;
}

// Doc 34: revive the dead, or bring a newcomer from the character library, at any time.
function arrivals(dead, newcomers) {
  const row = (p, act, label) => `<li><span><b>${esc(p.name)}</b> <small class="muted">${esc(p.role || "")}</small></span>
    <button class="small" data-arrive="${act}" data-slug="${esc(p.slug)}">${label}</button></li>`;
  return `<li class="os-label"><span>The dead</span></li>${dead.length ? dead.map((p) => row(p, "revive", "revive")).join("") : '<li class="muted">Nobody has died.</li>'}
    <li class="os-label"><span>Newcomers by boat</span></li>${newcomers.length ? newcomers.map((p) => row(p, "newcomer", "bring")).join("") : '<li class="muted">Everyone in the library is here.</li>'}`;
}

function sidePanel(agents, letters, held, seen, dead, newcomers) {
  const inbox = letters.length ? letters.map((e) => `<li class="${e.id > seen ? "new" : ""}"><div><b>${Desk.who(e.actor)}</b><span>${esc(Desk.time(e.round))}</span></div>
    ${esc(e.data?.line || e.text)}</li>`).join("") : Desk.empty("No prayers yet. Villagers pray at the Statue of Themis.");
  const people = agents.map((a) => `<li><span>${Desk.who(a.slug, true)}</span><button class="small${held.has(a.slug) ? " held" : ""}" data-a="${a.slug}" data-held="${held.has(a.slug) ? 1 : 0}">
    ${held.has(a.slug) ? "resume" : "pause"}</button></li>`).join("");
  return `<div class="os-side-tabs">${["Inbox", "Villagers", "Arrivals"].map((t) => `<button data-side="${t}" class="${t === side ? "on" : ""}">${t === "Inbox" ? "Prayers" : t}</button>`).join("")}</div>
    <ul class="fit-scroll os-inbox"${side === "Inbox" ? "" : " hidden"}>${inbox}</ul>
    <ul class="fit-scroll os-people"${side === "Villagers" ? "" : " hidden"}>${people}</ul>
    <ul class="fit-scroll os-arrivals"${side === "Arrivals" ? "" : " hidden"}>${arrivals(dead, newcomers)}</ul>`;
}

Desk.register("Overseer", async (el) => {
  const [agents, inbox, world, kinds, eco, dead, newcomers, buildable] = await Promise.all([
    Desk.api("/api/agents"), Desk.api("/api/overseer/inbox"), Desk.api("/api/world?include_map=false"),
    Desk.api("/api/overseer/world_event_kinds"), Desk.api("/api/economy"),
    Desk.api("/api/overseer/dead"), Desk.api("/api/overseer/newcomers"),
    Desk.api("/api/overseer/buildable").catch(() => []),  // doc 35: what can be raised
  ]);
  const fx = Desk.overseerFx, ctx = { agents, kinds, buildable, dead, newcomers };
  const held = new Set(world.paused_agents || []);
  Desk.people(agents);
  const letters = [...inbox].sort((x, y) => (y.id || 0) - (x.id || 0)); // newest first
  const seen = seenInbox, fresh = letters.filter((e) => (e.id || 0) > seen).length;
  const factors = Object.entries(eco.price_factors || {}).map(([k, v]) => `${k} x${v}`).join(", ") || "all normal";
  el.innerHTML = `<div class="os-page fit-page"><canvas class="os-statue" aria-hidden="true"></canvas>
    <div class="os-top"><h2>The hand of Pantheon</h2><span class="os-state ${world.paused ? "paused" : "live"}"><i></i>${world.paused ? "World paused" : "World running"}</span>
      <button id="pause-toggle" class="os-pause">${world.paused ? "Resume the world" : "Pause the world"}</button>
      <span class="os-stats">Treasury <b>€${eco.treasury}</b> | Prices <b>${esc(factors)}</b></span>
      ${fresh ? `<span class="os-new">${fresh} new message${fresh === 1 ? "" : "s"}</span>` : ""}</div>
    <div class="os-body"><nav class="os-book fit-scroll">${grimoire(fx)}</nav>
      <section class="os-cast">${castPanel(fx, ctx)}</section>
      <aside class="os-side">${sidePanel(agents, letters, held, seen, dead, newcomers)}</aside></div></div>`;
  seenInbox = Math.max(seenInbox, ...letters.map((e) => e.id || 0));
  const cast = el.querySelector(".os-cast");
  const bindCast = () => {
    const form = cast.querySelector("form");
    const effect = () => fx.EFFECTS.find((x) => x.id === form.dataset.form);
    form.oninput = (e) => { // a slider shows its value as you drag; the cast word follows the form
      if (e.target.matches(".os-slider")) {
        const out = e.target.parentElement.querySelector(".os-val"), u = out.dataset.unit;
        out.textContent = `${u === "€" ? "€" : ""}${e.target.value}${u === "x" ? "x" : ""}`;
      }
      form.querySelector(".os-go").textContent = fx.castWord(effect(), Object.fromEntries(new FormData(form).entries()));
    };
    form.onsubmit = async (e) => {
      e.preventDefault();
      const fields = Object.fromEntries(new FormData(form).entries());
      const raise = form.dataset.form === "build" && (ctx.buildable || []).find((b) => b.key === fields.place);
      if (raise && !raise.rebuild) {  // doc 35: placed by hand on the map, with its outline on the mouse
        Placer.start({ kind: raise.key, name: raise.name, w: raise.w, h: raise.h, message: fields.message });
        return;
      }
      const choice = effect().fields.find((x) => x.kind === "someone");
      if (choice && fields.agent === undefined) { form.querySelector(".done").textContent = choice.none; return; }
      const [path, body] = SEND[form.dataset.form](fields);
      const note = form.querySelector(".done"), name = fx.EFFECTS.find((x) => x.id === form.dataset.form).name;
      const when = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      try {
        await Desk.post(path, body);
        note.textContent = "Cast"; note.className = "done ok"; casts.unshift({ name, note: "done", ok: true, when });
        form.classList.remove("cast"); void form.offsetWidth; form.classList.add("cast"); // the burst plays again
        backdrop()?.pulse(0.9); // and she flares
        if (CHANGES_WHO.has(form.dataset.form)) setTimeout(() => { if (Desk.current === "Overseer") Desk.show("Overseer"); }, 500);
      } catch (err) {
        note.textContent = String(err.detail || "refused"); note.className = "done bad"; casts.unshift({ name, note: String(err.detail || "refused"), ok: false, when });
      }
    };
  };
  bindCast();
  backdrop()?.start(el.querySelector(".os-statue"), { fit: "box", cx: 0.5, lines: 90 });
  // Picking an effect redraws only the centre panel, so nothing else flickers.
  el.querySelector(".os-book").onclick = (e) => {
    const t = e.target.closest("[data-fx]");
    if (!t || t.dataset.fx === chosen) return;
    chosen = t.dataset.fx;
    el.querySelectorAll(".os-tile").forEach((b) => b.classList.toggle("on", b === t));
    cast.innerHTML = castPanel(fx, ctx);
    bindCast();
  };
  el.querySelectorAll("[data-side]").forEach((b) => (b.onclick = () => {
    side = b.dataset.side;
    el.querySelectorAll("[data-side]").forEach((x) => x.classList.toggle("on", x === b));
    el.querySelector(".os-inbox").hidden = side !== "Inbox";
    el.querySelector(".os-people").hidden = side !== "Villagers";
    el.querySelector(".os-arrivals").hidden = side !== "Arrivals";
  }));
  el.querySelectorAll("[data-arrive]").forEach((b) => (b.onclick = async () => {
    b.disabled = true;
    try { await Desk.post(`/api/overseer/${b.dataset.arrive}`, { slug: b.dataset.slug }); } catch (err) { b.textContent = String(err.detail || "refused"); return; }
    Desk.show("Overseer");
  }));
  el.querySelector("#pause-toggle").onclick = (e) => Busy.press(e.currentTarget, world.paused,
    () => Desk.post(`/api/overseer/${world.paused ? "resume" : "pause"}`).then(() => Desk.show("Overseer")));
  el.querySelectorAll("[data-a]").forEach((b) => (b.onclick = async () => {
    await Desk.post(`/api/overseer/agents/${b.dataset.a}/${b.dataset.held === "1" ? "resume" : "pause"}`);
    Desk.show("Overseer");
  }));
});
})();
