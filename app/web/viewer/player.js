// The "You" tab (plan 27): play your own villager. Join with a name and a colour. When the
// round reaches you, the world waits: use the villagers' own tools with the same budget, then
// end the turn. A villager who speaks to you gets a short turn from you to answer.
(() => {
"use strict";
const { esc, api, post } = Panels;
const READ_ONLY = document.documentElement.dataset.readOnly === "1";
const STATS = ["health", "energy", "fullness", "mood", "social"];
const GROUPS = [["situational", "Right now"], ["place", "Here"], ["core", "Everyday"]];
const KINDS = { regular: "your turn", boost: "your turn", reaction: "answer", conversation: "conversation",
  event_leader: "you lead the event", event_attendee: "at the event" };

let last = null, deadline = 0, clock = null, current = null; // current: the Viewer state last rendered
const opened = new Set(); // tool forms left open between renders
const results = [];       // this session's actions, newest first

function people(state, me) {
  return Object.values(state.agents).filter((a) => a.body && a.body.slug !== me.slug && a.body.place === me.place
    && !["dead", "away"].includes(a.body.status)).map((a) => a.body.name.split(" ")[0]);
}

function joinForm(el, v) {
  const back = v.joined && v.body.status === "away";
  el.innerHTML = `<h4>${back ? `${esc(v.body.name)} is away from the island` : "Step onto the island"}</h4>
    <p class="muted">You become a villager: hungry, tired, paid and judged like the others. You get a turn
      each hour, with the same tools and the same number of actions.</p>
    <form id="pl-join" class="pl-join"><label>Name <input name="name" maxlength="40" required value="${esc(v.joined ? v.body.name : "")}"></label>
      <label>Colour <input type="color" name="colour" value="${esc(last?.colour || "#c9824a")}"></label>
      <button type="submit">${back ? "Come back" : "Join"}</button></form><p id="pl-note" class="t"></p>`;
  el.querySelector("#pl-join").onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target.elements, r = await post("/api/player/join", { name: f.name.value, colour: f.colour.value });
    if (r.detail) { el.querySelector("#pl-note").textContent = r.detail; return; }
    render(current);
  };
}

function stats(b) {
  const bars = STATS.map((s) => `<div class="pl-stat" title="${s} ${b[s]}"><span>${s}</span>
    <meter min="0" max="100" low="25" high="60" optimum="100" value="${b[s]}"></meter><b>${b[s]}</b></div>`).join("");
  return `<div class="pl-stats">${bars}<div class="pl-stat"><span>cash</span><b>€${b.credits}</b></div></div>`;
}

function turnBox(t) {
  if (!t) return `<p class="pl-wait">Not your turn. The village plays in order; the world stops for you when your turn comes.</p>`;
  const said = t.trigger.length ? `<ul class="pl-trigger">${t.trigger.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
  return `<div class="pl-turn"><div class="pl-turn-head"><b>${esc(KINDS[t.kind] || t.kind)}</b>
    <span>${t.actions_left} actions</span><span>${t.minutes_left} min</span><span id="pl-clock"></span></div>${said}
    <form id="pl-end"><input name="mood" maxlength="40" placeholder="how you feel (optional)">
      <input name="intention" maxlength="120" placeholder="what you mean to do next (optional)">
      <button type="submit">End turn</button></form></div>`;
}

function toolList(v, state) {
  if (!v.turn) return "";
  const ctx = { people: people(state, v.body), items: v.items, places: Object.values(state.places).filter((p) => p.kind !== "home").map((p) => p.name) };
  return GROUPS.map(([tier, title]) => {
    const tools = v.tools.filter((t) => t.tier === tier);
    if (!tools.length) return "";
    return `<div class="pl-group"><h5>${title}</h5>${tools.map((t) => `<details class="pl-tool" data-name="${esc(t.name)}" ${opened.has(t.name) ? "open" : ""}>
      <summary>${esc(t.name.replace(/_/g, " "))}<small>${esc(t.about.split("\n")[0])}</small></summary>${PlayerForms.form(t, ctx)}</details>`).join("")}</div>`;
  }).join("");
}

function tickClock() {
  const el = document.getElementById("pl-clock");
  if (!el) return;
  if (current?.world?.paused) { deadline += 1000; el.textContent = "paused"; return; }
  const left = Math.max(0, Math.round((deadline - Date.now()) / 1000));
  el.textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")} left`;
}

async function render(state) {
  current = state;
  const el = document.getElementById("me");
  if (READ_ONLY) { el.innerHTML = `<h4>You (read-only)</h4><p class="muted">Playing is off on the read-only UI.</p>`; return; }
  const v = await api("/api/player");
  if (v.detail) { el.innerHTML = `<p class="muted">${esc(v.detail)}</p>`; return; }
  if (!v.joined || v.body.status === "away") return joinForm(el, v);
  const b = v.body, place = state.places[b.place]?.name || b.place;
  last = { colour: state.agents[b.slug]?.colour };
  el.innerHTML = `<div class="pl-head"><h4>${esc(b.name)}</h4><span>${esc(b.status)} at ${esc(place)}</span>
      <button id="pl-leave" title="Leave the island for now: no turns, no hunger">Leave</button></div>
    ${stats(b)}${turnBox(v.turn)}${toolList(v, state)}
    ${results.length ? `<ol class="pl-log">${results.slice(0, 6).map((r) => `<li class="${r.ok ? "" : "bad"}"><b>${esc(r.tool)}</b> ${esc(r.text)}</li>`).join("")}</ol>` : ""}
    <details class="pl-see" open><summary>What you see</summary><pre>${esc(v.where)}</pre></details>
    <details class="pl-see"><summary>What happened to you</summary><ol>${v.news.slice().reverse().map((n) => `<li>${esc(n)}</li>`).join("")}</ol></details>`;
  if (v.turn) deadline = Date.now() + v.turn.seconds_left * 1000;
  clearInterval(clock); clock = setInterval(tickClock, 1000); tickClock();
  el.querySelector("#pl-leave").onclick = () => post("/api/player/leave").then(() => render(state));
  el.querySelectorAll(".pl-tool").forEach((d) => (d.ontoggle = () => (d.open ? opened.add(d.dataset.name) : opened.delete(d.dataset.name))));
  el.querySelectorAll("form.pf").forEach((f) => (f.onsubmit = async (e) => {
    e.preventDefault();
    const tool = v.tools.find((t) => t.name === f.dataset.tool);
    const r = await post("/api/player/act", { tool: tool.name, args: PlayerForms.read(f, tool) });
    results.unshift({ tool: tool.name.replace(/_/g, " "), ok: !r.detail, text: r.detail || r.result });
    render(state);
  }));
  const end = el.querySelector("#pl-end");
  if (end) end.onsubmit = async (e) => {
    e.preventDefault();
    await post("/api/player/end", { mood: end.elements.mood.value || null, intention: end.elements.intention.value || null });
  };
}

// Live messages: render again when your turn opens or closes.
function onTurn(msg, state, visible) {
  if (msg.state === "started" || (visible && msg.state === "ended")) render(state);
}

window.Player = { render, onTurn };
})();
