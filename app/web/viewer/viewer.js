// The Viewer: live village from /api/world and the /api/stream event feed.
(() => {
"use strict";

const canvas = document.getElementById("map");
const ctx = canvas.getContext("2d");
const T = Draw.T;
const state = { world: null, places: {}, agents: {}, feed: [], selected: null, live: [], replay: null };
const SPEECH = { said: "line", asked: "line", announced: "line", whispered: null };

const api = (path, opts) => fetch(path, opts).then((r) => r.json());
const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const timeOf = (round) => { const h = (6 + round) % 24, d = Math.floor((6 + round) / 24) + 1; return `D${d} ${String(h).padStart(2, "0")}:00`; };

function shade(hex, f) {
  const n = parseInt(hex.slice(1), 16);
  const c = [n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.round(v * f));
  return `rgb(${c.join(",")})`;
}

function slot(place, i, n) {
  const p = state.places[place];
  if (!p) return [24 * T, 16 * T];
  if (!p.indoor && p.kind !== "pond") {
    const cols = Math.max(1, Math.floor((p.w - 1) / 2));
    return [(p.x + 1 + (i % cols) * 2) * T + 8, (p.y + 1 + Math.floor(i / cols) * 2) * T + 10];
  }
  const [dx, dy] = p.door;
  return [(dx + (i - (n - 1) / 2) * 0.9) * T + 8, dy * T + 10];
}

function placeAgents(animate) {
  const groups = {};
  for (const a of Object.values(state.agents)) (groups[a.body.place] ||= []).push(a);
  for (const [place, list] of Object.entries(groups)) {
    list.sort((a, b) => a.body.home - b.body.home);
    list.forEach((a, i) => {
      const [x, y] = slot(place, i, list.length);
      if (a.x === undefined || !animate) { a.x = a.tx = x; a.y = a.ty = y; return; }
      if (a.tx !== x || a.ty !== y) { a.fx = a.x; a.fy = a.y; a.tx = x; a.ty = y; a.t0 = performance.now(); a.moving = true; }
    });
  }
}

function placeOverseer(place) {
  if (!place) { state.overseer = null; return; }
  const [x, y] = slot(place, -1.5, 1);
  state.overseer = { ...(state.overseer || {}), place, x, y: y - 6 };
}

function applyWorld(world, animate) {
  state.world = { ...(state.world || {}), ...world };
  if (world.places) world.places.forEach((p) => (state.places[p.key] = p));
  for (const body of world.agents) {
    const a = (state.agents[body.slug] ||= { colour: "#8fbf8f" });
    a.body = body;
  }
  placeAgents(animate);
  renderClock();
  renderBadges();
}

async function refresh(animate = true) {
  if (state.replay !== null) return;
  const [world, overseer] = await Promise.all([api("/api/world?include_map=false"), api("/api/overseer/where")]);
  applyWorld(world, animate);
  placeOverseer(overseer.place);
}

function renderClock() {
  const w = state.replay !== null ? { ...state.world, ...state.replayWorld } : state.world;
  document.getElementById("clock").textContent = (state.replay !== null ? "REPLAY | " : "") +
    `${w.time} | ${w.weather}${w.night ? " | night" : ""} | round ${w.round}`;
  document.getElementById("play").innerHTML = w.paused ? "&#9654;" : "&#10074;&#10074;";
}

function renderBadges() {
  const el = document.getElementById("badges");
  el.innerHTML = Object.entries(state.agents).map(([slug, a]) => {
    const b = a.body;
    return `<div class="badge${a.acting ? " acting" : ""}" data-slug="${slug}">
      <span class="n" style="color:${a.colour}">${esc(b.name.split(" ")[0])}</span>
      <span class="s">&#9829;${b.health} &#9889;${b.energy} &#127838;${b.fullness} ${b.status === "awake" ? "" : b.status}</span></div>`;
  }).join("");
}

function addFeed(e) {
  if (!e.text) return;
  state.feed.push(e);
  if (state.feed.length > 400) state.feed.shift();
  const filter = document.getElementById("feed-filter").value;
  if (filter && e.actor !== filter && e.target !== filter) return;
  const li = document.createElement("li");
  li.className = `k-${e.kind}`;
  li.innerHTML = `<span class="t">${timeOf(e.round)}</span>${esc(e.text)}`;
  const list = document.getElementById("feed");
  list.prepend(li);
  while (list.children.length > 200) list.lastChild.remove();
}

function onWorldEvent(e) {
  if (state.replay !== null) return;
  addFeed(e);
  const a = state.agents[e.actor];
  if (a && e.kind in SPEECH) {
    a.bubble = SPEECH[e.kind] ? e.data.line : "...";
    a.bubbleUntil = performance.now() + 7000;
  } else if (e.kind === "overseer_appeared") {
    placeOverseer(e.data.to);
    if (state.overseer && e.data.line) { state.overseer.bubble = e.data.line; state.overseer.bubbleUntil = performance.now() + 9000; }
  } else if (a && e.kind === "emoted") {
    a.bubble = `*${e.data.emote}*`; a.bubbleUntil = performance.now() + 3000;
  }
  if (["moved", "collapsed", "slept", "woke", "faded", "fainted"].includes(e.kind)) refresh(true);
}

function onMessage(msg) {
  if (msg.type === "world.event") onWorldEvent(msg.event);
  else if (msg.type === "turn.started" || msg.type === "turn.ended") {
    const a = state.agents[msg.agent];
    if (a) a.acting = msg.type === "turn.started";
    renderBadges();
    if (msg.type === "turn.ended") refresh(true);
  } else if (msg.type === "turn.tool" && msg.agent === state.selected) {
    state.live.unshift(msg); state.live = state.live.slice(0, 12); renderCard();
  } else if (msg.type === "round.ended" || msg.type === "round.started") refresh(true);
}

async function openCard(slug) {
  state.selected = slug; state.live = [];
  state.detail = await api(`/api/agents/${slug}`);
  renderCard();
}

function renderCard() {
  const d = state.detail, el = document.getElementById("card");
  if (!d || !state.selected) { el.classList.add("hidden"); return; }
  const b = d.body;
  const rels = [...d.relationships].sort((x, y) => Math.abs(y.trust - 50) + Math.abs(y.feeling) - Math.abs(x.trust - 50) - Math.abs(x.feeling)).slice(0, 5);
  const name = (slug) => (state.agents[slug]?.body.name || slug).split(" ")[0];
  el.innerHTML = `<span class="close" onclick="closeCard()">x</span>
    <h3 style="color:${d.colour}">${esc(d.name)}</h3>
    <div class="row">${esc(d.role)} | ${esc(d.temperament)}</div>
    <div class="row">at ${esc(state.places[b.place]?.name || b.place)} | ${b.status}${b.mood_word ? " | feels " + esc(b.mood_word) : ""}</div>
    <div class="stats"><span>&#9829; ${b.health}</span><span>&#9889; ${b.energy}</span><span>&#127838; ${b.fullness}</span><span>&#9786; ${b.mood}</span><span>&#9775; ${b.social}</span><span>&#162; ${b.credits}</span></div>
    <div class="row">intends: ${esc(b.intention || "-")}</div>
    <div class="row">carries: ${esc(d.items.join(", ") || "nothing")}</div>
    ${state.live.length ? `<h4>This turn</h4><ul class="live">${state.live.map((c) => `<li class="${c.refused ? "refused" : ""}">${esc(c.tool)}: ${esc(c.result)}</li>`).join("")}</ul>` : ""}
    <h4>People</h4><ul>${rels.map((r) => `<li>${esc(name(r.other))}: ${r.level}, trust ${r.trust}, feeling ${r.feeling}${r.opinion ? " - " + esc(r.opinion) : ""}</li>`).join("")}</ul>
    <h4>Recently</h4><ul>${d.observations.slice(-8).reverse().map((o) => `<li>${esc(o.text)}</li>`).join("")}</ul>
    <h4>Diary</h4><ul>${d.diary.slice(-2).map((e) => `<li>Day ${e.day}: ${esc(e.text)}</li>`).join("") || "<li>-</li>"}</ul>`;
  el.classList.remove("hidden");
}
window.closeCard = () => { state.selected = null; renderCard(); };

function agentAt(px, py) {
  let best = null, dist = 14;
  for (const [slug, a] of Object.entries(state.agents)) {
    const d = Math.hypot(a.x - px, a.y - 4 - py);
    if (d < dist) { best = slug; dist = d; }
  }
  return best;
}

function frame(now) {
  if (state.world?.map) {
    const grid = state.world.map.grid;
    for (let y = 0; y < grid.length; y++) for (let x = 0; x < grid[y].length; x++) Draw.tile(ctx, grid[y][x], x, y, now);
    Object.values(state.places).filter((p) => p.indoor).forEach((p) => Draw.building(ctx, p));
    for (const a of Object.values(state.agents)) {
      if (a.moving) {
        const k = Math.min(1, (now - a.t0) / 1500);
        a.x = a.fx + (a.tx - a.fx) * k; a.y = a.fy + (a.ty - a.fy) * k;
        if (k >= 1) a.moving = false;
      }
    }
    const list = Object.values(state.agents).sort((a, b) => a.y - b.y);
    list.forEach((a) => Draw.sprite(ctx, a, now));
    if (state.overseer && state.replay === null) Draw.overseer(ctx, state.overseer, now);
    Draw.sky(ctx, state.world, now);
    Object.values(state.places).forEach((p) => Draw.label(ctx, p));
    list.forEach((a) => Draw.bubble(ctx, a, now));
    if (state.overseer && state.replay === null) Draw.bubble(ctx, state.overseer, now);
  }
  requestAnimationFrame(frame);
}

async function showReplay(round) {
  const r = await api(`/api/world/replay?round=${round}`);
  state.replay = round;
  state.replayWorld = { time: r.time, night: r.night, weather: r.weather, round: r.round };
  for (const body of r.agents) {
    const a = state.agents[body.slug];
    if (a) a.body = { ...a.body, place: body.place, status: body.status };
  }
  placeAgents(true);
  renderClock();
  const list = document.getElementById("feed");
  list.innerHTML = "";
  r.events.forEach((e) => { if (e.text) list.insertAdjacentHTML("beforeend", `<li class="k-${e.kind}"><span class="t">${timeOf(e.round)}</span>${esc(e.text)}</li>`); });
}

async function toggleReplay() {
  const slider = document.getElementById("replay-round");
  if (state.replay === null) {
    slider.max = String(state.world.round);
    slider.value = String(Math.max(0, state.world.round - 1));
    slider.classList.remove("hidden");
    document.body.classList.add("replaying");
    await showReplay(Number(slider.value));
  } else {
    state.replay = null;
    slider.classList.add("hidden");
    document.body.classList.remove("replaying");
    document.getElementById("feed").innerHTML = "";
    const keep = state.feed; state.feed = []; keep.forEach(addFeed);
    await refresh(true);
  }
}

async function start() {
  const [world, agents, events] = await Promise.all([api("/api/world"), api("/api/agents"), api("/api/world/events?limit=120")]);
  for (const a of agents) state.agents[a.slug] = { colour: a.colour, hair: shade(a.colour, 0.45), body: a.body };
  const filter = document.getElementById("feed-filter");
  agents.forEach((a) => filter.insertAdjacentHTML("beforeend", `<option value="${a.slug}">${esc(a.name)}</option>`));
  applyWorld(world, false);
  events.forEach(addFeed);
  const source = new EventSource("/api/stream");
  source.onmessage = (m) => onMessage(JSON.parse(m.data));
  requestAnimationFrame(frame);
}

document.getElementById("replay").onclick = toggleReplay;
document.getElementById("replay-round").oninput = (e) => showReplay(Number(e.target.value));
document.getElementById("play").onclick = () => post(state.world.paused ? "/api/overseer/resume" : "/api/overseer/pause").then(() => refresh(false));
document.getElementById("step").onclick = () => post("/api/overseer/step", { rounds: 1 });
document.getElementById("speed").onchange = (e) => post("/api/overseer/speed", { seconds_per_round: Number(e.target.value) });
document.getElementById("feed-filter").onchange = () => { document.getElementById("feed").innerHTML = ""; const keep = state.feed; state.feed = []; keep.forEach(addFeed); };
document.getElementById("badges").onclick = (e) => { const b = e.target.closest(".badge"); if (b) openCard(b.dataset.slug); };
canvas.onclick = (e) => {
  const r = canvas.getBoundingClientRect();
  const slug = agentAt((e.clientX - r.left) * (768 / r.width), (e.clientY - r.top) * (512 / r.height));
  if (slug) openCard(slug); else window.closeCard();
};
start();
})();
