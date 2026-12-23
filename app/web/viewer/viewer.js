// The Viewer: Halden island in 2.5D, live from /api/stream, with a free camera.
(() => {
"use strict";
const { api, post, timeOf, esc } = Panels;
const READ_ONLY = document.documentElement.dataset.readOnly === "1";
const $ = (id) => document.getElementById(id);
const canvas = $("map"), stage = $("stage");
let ctx = canvas.getContext("2d");  // the lights pass draws the same list into its own layer
const { Cam } = Iso;
const state = {
  world: null, places: {}, agents: {}, feed: [], seen: new Set(), turns: new Map(), gone: new Set(), selected: null,
  detail: null, replay: null, replayWorld: null, overseer: null, trees: [], lamps: [], view: { w: 0, h: 0, dpr: 1 },
};
const SPEECH = { said: "line", asked: "line", announced: "line", told: "line", whispered: null };

function hair(hex) {
  const n = parseInt(hex.slice(1), 16);
  return `rgb(${[n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.round(v * 0.45)).join(",")})`;
}

function resize() {
  const r = stage.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  // A hidden World view (another tab open) measures 0 by 0. Sizing the canvas to that would blank
  // it, and at night the lights pass would then draw from an empty canvas and stop the loop.
  if (r.width < 1 || r.height < 1) return;
  const first = !state.view.w;
  // Setting a canvas size blanks it, so only do it when the size really changed.
  if (!first && Math.round(r.width) === Math.round(state.view.w) && Math.round(r.height) === Math.round(state.view.h) && dpr === state.view.dpr) return;
  state.view = { w: r.width, h: r.height, dpr };
  canvas.width = Math.round(r.width * dpr);
  canvas.height = Math.round(r.height * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (first) Iso.fit(r.width, r.height);
}

function slot(place, i, n) {
  const p = state.places[place];
  if (!p) return [24, 16];
  const site = p.kind === "site" || p.building;  // builders stand in front of the works, not in them
  if (!p.indoor && p.kind !== "pond" && !site) {
    const cols = Math.max(1, Math.floor((p.w - 0.6) / 1.4));
    // In the Park the first row stands in front of the benches, not among them (the user's report).
    const park = p.kind === "park" && p.h >= 2, front = park ? 1.0 : 0.6, step = park ? 0.75 : 1.1;
    return [p.x + 0.7 + (i % cols) * 1.4, p.y + front + (Math.floor(i / cols) % Math.max(1, p.h)) * step];
  }
  // In rows in front of the door, as wide as the building's front; more wrap into a row further out.
  const [dx, dy] = p.door, per = Math.max(3, Math.floor(p.w / 0.7)), row = Math.floor(i / per);
  const inRow = Math.min(per, n - row * per);
  return [dx + 0.5 + ((i % per) - (inRow - 1) / 2) * 0.7, dy + 0.55 + row * 0.8];
}

// A villager at an indoor place's door (or a building site's) sorts against its building as a whole: in front of it
// when the door faces the camera, behind it when the door faces away. (Sorted by the building's
// middle, the far end of a long row could fall behind the Hall in some views.)
function atDoorDepth(a) {
  const own = Iso.depth(a.gx, a.gy), p = state.places[a.body?.place];
  if (!(p?.indoor || p?.kind === "site" || p?.building) || a.moving || !p.door) return own;
  const middle = Iso.depth(p.x + p.w / 2, p.y + p.h / 2);
  const facing = Iso.depth(p.door[0], p.door[1] + 1) > Iso.depth(p.door[0], p.door[1]);
  return facing ? Math.max(own, middle + 0.1) : Math.min(own, middle - 0.1);
}

function placeAgents(animate) {
  const groups = {};
  const buried = (b) => b.status === "dead" && b.buried_round != null; // under a headstone: no spot
  const away = (b) => b.status === "away"; // your villager off the island (plan 27): not drawn
  for (const a of Object.values(state.agents)) if (a.body && !buried(a.body) && !away(a.body)) (groups[a.body.place] ||= []).push(a);
  for (const [place, list] of Object.entries(groups)) {
    list.sort((a, b) => a.body.home - b.body.home);
    list.forEach((a, i) => {
      const [x, y] = slot(place, i, list.length);
      if (a.gx === undefined || !animate) { a.gx = a.tx = x; a.gy = a.ty = y; return; }
      if (a.tx !== x || a.ty !== y) Paths.start(a, x, y, performance.now());  // along the paths (doc 34)
    });
  }
}

// ``keepCamera``: a map that changed under the camera (a place built) keeps its zoom and view.
function leave(slug) {
  delete state.agents[slug];
  document.querySelector(`#feed-filter option[value="${slug}"]`)?.remove();
  if (state.selected === slug) { state.selected = null; $("card").classList.add("hidden"); }
  if (Cam.follow === slug) Cam.follow = null;
}

// Someone new came onto the island: their colour, and their line in the feed's filter.
async function learnFaces() {
  for (const p of await api("/api/agents")) {
    const a = state.agents[p.slug];
    if (!a || a.known) continue;
    Object.assign(a, { colour: p.colour, hair: hair(p.colour), known: true });
    if (!document.querySelector(`#feed-filter option[value="${p.slug}"]`)) $("feed-filter").insertAdjacentHTML("beforeend", `<option value="${p.slug}">${esc(p.name)}</option>`);
  }
  Panels.renderBadges(state);
}

function applyWorld(world, animate, keepCamera = false) {
  state.world = Buildings.world = { ...(state.world || {}), ...world };
  if (world.places) world.places.forEach((p) => (state.places[p.key] = p));
  if (world.places) Ground.setPlaces(Object.values(state.places));  // their paving and crops are terrain
  if ("snow" in world) window.Snow?.set(world.snow);  // plan 39: how deep it lies
  // doc 35: each place's live state (open, condition, state, fire, overgrowth) on every refresh
  for (const [key, live] of Object.entries(world.place_states || {})) if (state.places[key]) Object.assign(state.places[key], live);
  // A place was built, or a building site came or went: the map itself changed, so fetch it whole.
  const live = Object.keys(world.place_states || {});
  if (!world.places && live.length && (live.some((k) => !state.places[k]) || Object.keys(state.places).some((k) => !world.place_states[k]))) reloadMap();
  if (world.map) {
    Ground.setGrid(world.map.grid);
    state.grid = world.map.grid;  // plan 39: where the open sea is (creatures.js)
    Paths.setGrid(world.map.grid, world.map.walkable);
    if (!keepCamera) Iso.fit(state.view.w, state.view.h);
    state.trees = []; state.lamps = [];
    state.pier = [];
    world.map.grid.forEach((row, y) => [...row].forEach((ch, x) => {
      if (ch === "W") state.pier.push([x, y]);
      if (ch === "T") state.trees.push([x, y]);
      if (ch === "." && Ground.hash(x, y) < 0.07) state.lamps.push([x, y]);
    }));
  }
  const here = new Set(world.agents.map((b) => b.slug));
  for (const slug of Object.keys(state.agents)) if (!here.has(slug)) leave(slug);  // the Overseer took them out
  if (world.agents.some((b) => !state.agents[b.slug])) learnFaces();
  for (const body of world.agents) {
    const a = (state.agents[body.slug] ||= { colour: "#8fbf8f", hair: "#333" });
    a.body = body;
    a.working = world.working?.[body.slug] || 0;  // doc 34: hours left in a work block
    a.infected = (world.infected || []).includes(body.slug);  // doc 35: looks pale
    a.gun = world.guns?.[body.slug] || null;
    a.shutIn = !!state.places[body.place]?.boarded;
    a.panic = body.status === "awake" && (world.zombies || []).some((z) => world.agents.find((b) => b.slug === z)?.place === body.place);
  }
  const sailing = Creatures.atSea(world);  // plan 39: drawn on the fishing boat instead
  for (const a of Object.values(state.agents)) a.atSea = !!a.body && sailing.has(a.body.slug);
  Paths.setOvergrown(world.overgrown_roads);  // doc 35: overgrown roads are slow
  placeAgents(animate);
  renderClock();
  Panels.renderBadges(state);
}

// Doc 35: the whole map again (its grid and places), when a place is built or removed. The map
// fades out, the new one is drawn at the same zoom and view, and it fades back in.
const FADE_MS = 280;
let reloading = false;
async function reloadMap() {
  if (reloading) return;
  reloading = true;
  try {
    canvas.style.transition = `opacity ${FADE_MS}ms ease`;
    canvas.style.opacity = "0";
    const [world] = await Promise.all([api("/api/world"), new Promise((r) => setTimeout(r, FADE_MS))]);
    state.places = {};
    applyWorld(world, true, true);  // walkers carry on; the camera does not move
    requestAnimationFrame(() => (canvas.style.opacity = "1"));
  } catch {
    canvas.style.opacity = "1";
  } finally { reloading = false; }
}

async function refresh(animate = true) {
  if (state.replay !== null) return;
  const [world, where] = await Promise.all([api("/api/world?include_map=false"), api("/api/overseer/where")]);
  applyWorld(world, animate);
  setOverseer(where.place);
}

function setOverseer(place) {
  if (!place) { state.overseer = null; return; }
  const p = state.places[place];
  state.overseer = { ...(state.overseer || {}), place, gx: p ? p.door[0] - 0.4 : 24, gy: p ? p.door[1] + 0.9 : 16 };
}

const status = { text: "", until: 0, wait: false };
// Dynamic mode (plan 31): the villagers who think now, and the walkers who wait at the door of a
// busy place. A waiting walker sends nothing to the model, so it is not counted as acting.
function showActing() {
  const open = Object.values(state.agents).filter((x) => x.acting);
  const waiting = open.filter((x) => x.waiting);
  const thinking = open.length - waiting.length;
  if (open.length < 2 && !waiting.length) return;
  let text = `${thinking} ${thinking === 1 ? "villager is" : "villagers are"} acting`;
  if (waiting.length === 1) text += `, 1 is waiting outside ${state.places[waiting[0].waiting]?.name || waiting[0].waiting}`;
  else if (waiting.length) text += `, ${waiting.length} are waiting outside busy places`;
  setStatus(`${text}.`, 0, false);
}

function setStatus(text, untilMs = 0, wait = false) {
  Object.assign(status, { text, until: untilMs, wait });
  drawStatus();
}
function drawStatus() {
  const el = $("status");
  let text = status.text;
  if (status.until) {
    const left = Math.max(0, Math.round((status.until - Date.now()) / 1000));
    text += left ? ` (${left >= 60 ? `${Math.floor(left / 60)} min ${left % 60} s` : `${left} s`})` : "";
  }
  el.textContent = text;
  el.title = text;
  el.classList.toggle("wait", status.wait);
}
setInterval(drawStatus, 1000);

function showPaused(paused) {
  const b = $("play");
  b.textContent = paused ? "Paused" : "Running";
  b.classList.toggle("running", !paused);
  b.title = paused ? "Paused: click to resume" : "Running: click to pause (it stops after the turn in progress)";
  $("clock").classList.toggle("dimmed", paused);
}

function renderClock() {
  const w = state.replay !== null ? { ...state.world, ...state.replayWorld } : state.world;
  showPaused(!!state.world.paused && state.replay === null);
  $("clock").textContent = (state.replay !== null ? "REPLAY | " : "") +
    `${w.time} | ${w.weather}${w.night ? " | night" : ""}${w.boat ? " | boat in" : ""} | round ${w.round}`;
}

// Doc 35: events that change what the map shows at once (a landing, a fire, a building).
const NOW_EVENTS = new Set(["aid_landed", "aid_left", "fire_started", "fire_out", "overseer_fire",
  "overseer_fire_out", "place_built", "place_destroyed", "overseer_built", "site_chosen", "turned",
  "outbreak_cured", "evacuated", "aid_returning", "zombie_here", "zombie_down", "boarded_up", "unboarded",
  "overseer_influence", "overseer_money", "overseer_removed", "revived", "newcomer_arrived"]);

function onWorldEvent(e) {
  if (state.replay !== null) return;
  Panels.addFeed(state, e, true);
  const a = state.agents[e.actor];
  Poses.note(a, e);  // doc 34: talk, work and eat poses
  if (e.actor === "soldiers" && (e.kind === "shot" || e.kind === "zombie_shot")) Crew.fire(e.place, performance.now());  // the soldiers there
  sounds(e);  // doc 35: one sound per event (shots, the fire bell, a hammer blow, the helicopter)
  if (NOW_EVENTS.has(e.kind)) refresh(true);  // doc 35: the Overseer's acts show at once, not next hour
  if (a && e.kind in SPEECH) { a.bubble = SPEECH[e.kind] ? e.data.line : "..."; a.bubbleUntil = performance.now() + 8000; }
  else if (a && e.kind === "emoted" && !a.moving) { a.bubble = `*${e.data.emote}*`; a.bubbleUntil = performance.now() + 3000; }
  if (e.kind === "overseer_appeared") {
    setOverseer(e.data.to);
    if (state.overseer && e.data.line) { state.overseer.bubble = e.data.line; state.overseer.bubbleUntil = performance.now() + 10000; }
  }
  if (["moved", "fled", "broke_in", "collapsed", "slept", "woke", "faded", "died", "carried_body", "buried", "fainted", "boat_docked", "detained", "ruling"].includes(e.kind)) refresh(true);
}

function onMessage(msg) {
  window.Desk?.live(msg);
  Busy.seen(msg);
  if (msg.type === "world.event") return onWorldEvent(msg.event);
  if (msg.type === "world.ended") return window.Ending?.check();  // doc 34: the popup
  if (msg.type === "system.status") {
    Paths.setDeadline(msg.state === "between_hours" ? msg.until_ms : 0);
    const waiting = ["rate_limit", "night_work", "printer", "summary", "hour_start"].includes(msg.state);
    return setStatus(msg.text, msg.until_ms || 0, waiting);
  }
  if (msg.type === "player.turn") {
    if (msg.state === "started") { showTab("me"); setStatus("Your turn: the world waits for you.", 0, false); }
    else Player.onTurn(msg, state, !$("me").classList.contains("hidden"));
    return;
  }
  if (msg.type === "turn.started") {
    const who = state.agents[msg.agent]?.body?.name || msg.agent;
    setStatus(`${who} is thinking (${msg.kind} turn at ${state.places[msg.place]?.name || msg.place}).`, 0, false);
    if (Cam.follow === "auto" || (Cam.follow && !state.selected)) Cam.followSlug = msg.agent;
  }
  if (msg.type === "walk.waiting" || msg.type === "walk.resumed") {  // a walker at a busy door
    const a = state.agents[msg.agent];
    if (a) a.waiting = msg.type === "walk.waiting" ? msg.place : null;
    showActing();
    return;
  }
  if (msg.type.startsWith("turn.")) {
    Panels.onTurn(state, msg);
    const a = state.agents[msg.agent];
    if (a && (msg.type === "turn.started" || msg.type === "turn.ended")) {
      a.acting = msg.type === "turn.started";
      a.waiting = null;
      showActing();
      Panels.renderBadges(state);
      if (msg.type === "turn.ended") { refresh(true); if (state.selected === msg.agent) Panels.openCard(state, msg.agent); }
    }
    return;
  }
  if (msg.type.startsWith("round.") || msg.type === "aid.moved") refresh(true);  // aid.moved: the crews walk on
}

// Only what is on screen is drawn: a big island has thousands of trees.
function onScreen(x, y, margin = 140) {
  const [sx, sy] = Iso.screen(x, y);
  return sx > -margin && sy > -margin && sx < state.view.w + margin && sy < state.view.h + margin * 2;
}

// The depth of a place's far corner: its ground layer is drawn before anything on it.
// A deck tile inside the harbour (the quay), not out on the pier.
function inPort([x, y]) {
  const p = state.places.port;
  return !!p && x >= p.x && x < p.x + p.w && y >= p.y && y < p.y + p.h;
}
function groundDepth(p) {
  return Math.min(...[[p.x, p.y], [p.x + p.w, p.y], [p.x, p.y + p.h], [p.x + p.w, p.y + p.h]].map(([x, y]) => Iso.depth(x, y))) - 0.5;
}

// Doc 35: one-off sounds from events, from where they happen. Every sound plays once, when its
// event happens: nothing repeats while a fire burns, a site is worked or a helicopter flies (the
// user's rule of 2026-12-23: long-running sounds get annoying).
const EVENT_SOUNDS = { shot: ["shot"], zombie_shot: ["shot"], zombie_here: ["groan"], fire_alarm: ["bell"],
  aid_landed: ["rotor", "siren"], worked: ["hammer"] };
function sounds(e) {
  const p = state.places[e.place];
  if (!EVENT_SOUNDS[e.kind] || !p || (e.kind === "worked" && e.data?.site === undefined)) return;
  const [sx, sy] = Iso.screen(p.x + p.w / 2, p.y + p.h / 2);
  for (const name of EVENT_SOUNDS[e.kind]) {
    if (name === "siren" && !["medics", "firefighters"].includes(e.data?.kind)) continue;
    WorldSound.play(name, sx, sy, state.view.w, state.view.h);
  }
}

function objects(now) {
  const night = !!(state.replay !== null ? state.replayWorld?.night : state.world.night);
  Homes.update(Object.values(state.agents), state.places, now, night);  // who sleeps inside, doors, dark windows
  const list = [];
  for (const p of Object.values(state.places)) {
    if (!onScreen(p.x + p.w / 2, p.y + p.h / 2, 260)) continue;
    if (p.kind === "site" || p.building) list.push([Iso.depth(p.x + p.w / 2, p.y + p.h / 2), () => Construction.draw(ctx, p, now)]);  // doc 35
    else if (p.indoor) list.push([Iso.depth(p.x + p.w / 2, p.y + p.h / 2), () => Buildings.building(ctx, p, night, now)]);
    if ((p.overgrowth || 0) >= 20) list.push([Iso.depth(p.x + p.w / 2, p.y + p.h / 2) + 0.02, () => Overgrowth.place(ctx, p)]);  // doc 35
    if (night && p.fire) list.push([groundDepth(p), () => Fire.ground(ctx, p)]);  // its light, under the buildings
    if (p.fire || p.burnt) list.push([Iso.depth(p.x + p.w / 2, p.y + p.h / 2) + 0.01, () => Fire.draw(ctx, p, now)]);  // doc 35
    else if (Wear.rank(p) >= 2) list.push([groundDepth(p), () => OpenWear.draw(ctx, p)]);  // doc 35: litter, bare ground
    if (Outdoor.has(p)) {  // the open places: each prop at its own depth (outdoor.js)
      const graves = p.kind === "graveyard" ? Object.values(state.agents).filter((a) => a.body?.status === "dead" && a.body.buried_round != null).length : 0;
      for (const it of Outdoor.items(p, graves)) list.push([it[0], () => Outdoor.prop(ctx, it)]);
    }
    if (p.kind === "helipad") list.push([groundDepth(p) + 0.2, () => Heli.pad(ctx, p, night, now)]);  // doc 35
  }
  const zoom = Iso.Cam.zoom;
  for (const [x, y] of state.trees) if (zoom > 0.3 && onScreen(x, y)) list.push([Iso.depth(x + 0.5, y + 0.5), () => Trees.draw(ctx, x, y)]);
  for (const [x, y] of state.lamps) if (zoom > 0.4 && onScreen(x, y)) list.push([Iso.depth(x + 0.2, y + 0.2), () => Life.lamp(ctx, x, y, night)]);
  for (const t of state.pier || []) {  // the pier among the boat and the villagers (ground_tex.js)
    const [x, y] = t;
    if (inPort(t) || !onScreen(x, y)) continue;
    const back = Math.min(Iso.depth(x, y), Iso.depth(x + 1, y), Iso.depth(x, y + 1), Iso.depth(x + 1, y + 1));
    list.push([back, () => GroundTex.pierTile(ctx, x, y)]);
  }
  const port = state.places.port;
  // The boat sails in along a lane from the sea to the pier end, about 6 seconds, and out again
  // when it leaves (doc 34): k is 1 at the mooring, 0 out at sea.
  const want = state.world.boat && state.replay === null ? 1 : 0, dt = Math.min(0.1, (now - (state.boatT ?? now)) / 1000);
  state.boatT = now;
  state.boatK = state.boatK === undefined ? want : state.boatK + Math.sign(want - state.boatK) * Math.min(Math.abs(want - state.boatK), dt / 6);
  if (port && state.boatK > 0 && state.pier?.length) {
    // Moor at the far end of the pier, whichever way it runs.
    const [dx, dy] = port.door;
    const [px, py] = state.pier.reduce((a, b) => (Math.hypot(b[0] - dx, b[1] - dy) > Math.hypot(a[0] - dx, a[1] - dy) ? b : a));
    const west = px < dx - 1;
    const len = Math.hypot(px - dx, py - dy) || 1, [ox, oy] = [(px - dx) / len, (py - dy) / len], out = 30 * (1 - state.boatK) ** 2;
    const cx = (west ? px + 0.2 : px + 2.9) + ox * out, cy = (west ? py + 3.9 : py) + oy * out;
    // The bow points along the course: to the land sailing in, out to sea leaving.
    const leaving = want === 0, moving = state.boatK > 0 && state.boatK < 1;
    const dir = leaving ? [ox, oy] : [-ox, -oy];
    list.push([Iso.depth(cx, cy), () => Boat.draw(ctx, cx, cy, now, dir, moving)]);
  }
  for (const a of Object.values(state.agents)) {
    if (!a.body || a.body.status === "away" || a.atSea) { a.anchor = null; continue; }
    Paths.step(a, now);
    list.push([atDoorDepth(a) + 0.05, () => (a.anchor = Life.villager(ctx, a, now))]);
  }
  // Doc 35: Altis's people, the food crate and the helicopter.
  const w = state.world;
  Heli.update(w.flights, now);
  Crew.update(w, state.places, now);
  list.push(...Crew.items(() => ctx, state.places, now));
  list.push(...Creatures.items(() => ctx, state, now, (x, y) => onScreen(x, y)));  // plan 39
  const c = w.crate && state.places[w.crate.place];
  if (c) list.push([Iso.depth(c.x + c.w / 2, c.y + c.h / 2), () => Heli.crate(ctx, w.crate, state.places)]);
  const craft = Heli.craft(state.places, now);
  for (const c of craft) list.push([Iso.depth(c[0], c[1]) + (c.flying ? 0.5 : 0), () => { const [sx, sy] = Iso.screen(c[0], c[1], c[2]); Heli.body(ctx, sx, sy, now, c); }]);
  if (state.overseer && state.replay === null) list.push([Iso.depth(state.overseer.gx, state.overseer.gy), () => (state.overseer.anchor = Life.overseer(ctx, state.overseer, now))]);
  list.sort((p, q) => p[0] - q[0]);
  return { list, night };
}

function follow() {
  const slug = Cam.follow === "auto" ? Cam.followSlug : Cam.follow;
  const a = slug && state.agents[slug];
  if (!a) return;
  const [lx, ly] = Iso.local(a.gx, a.gy);
  Cam.x += (state.view.w / 2 - lx * Cam.zoom - Cam.x) * 0.08;
  Cam.y += (state.view.h / 2 - ly * Cam.zoom - Cam.y) * 0.08;
}

// Night (the user's report of 2026-12-18): lit windows must hide behind what stands in front of
// them. The same list is drawn again into a layer where a light paints (Eng.emit) and everything
// else erases, in the same order, and the layer is laid over the night sky.
let lights = null;
function lightsPass(list) {
  const { w, h, dpr } = state.view, main = ctx;
  lights ||= document.createElement("canvas");
  const size = main.canvas;  // the map, or a picture being taken (shoot)
  if (!w || !h || !size?.width || !size?.height) return;  // nothing to draw into yet
  if (lights.width !== size.width || lights.height !== size.height) { lights.width = size.width; lights.height = size.height; }
  const l = lights.getContext("2d");
  l.setTransform(1, 0, 0, 1, 0, 0); l.globalCompositeOperation = "source-over";
  l.clearRect(0, 0, lights.width, lights.height);
  l.setTransform(dpr, 0, 0, dpr, 0, 0); l.globalCompositeOperation = "destination-out";
  ctx = l; Eng.state.pass = "lights";
  try { list.forEach(([, draw]) => draw()); } finally { ctx = main; Eng.state.pass = "scene"; }
  ctx.drawImage(lights, 0, 0, w, h);
}

function frame(now) {
  paint(now);
  requestAnimationFrame(frame);
}

function paint(now, still = false) {
  const { w, h, dpr } = state.view;
  ctx.fillStyle = "#2b6896";
  ctx.fillRect(0, 0, w, h);
  if (state.world) {
    if (!still) Iso.ease();
    Models.frame(still);  // new building images wait until the zoom rests (models.js)
    Outdoor.frame(still);  // and so do the open places' props (outdoor.js)
    if (!still) follow();
    Ground.draw(ctx, dpr);
    Ground.waves(ctx, now);
    GroundTex.deck(ctx, (state.pier || []).filter(inPort), onScreen);  // the quay's planks, sharp close in
    Overgrowth.roads(ctx, state.world.overgrown_roads);  // doc 35: roads going green
    const { list, night } = objects(now);
    list.forEach(([, draw]) => draw());
    Placer.draw(ctx);  // doc 35: a building being placed by hand
    Life.sky(ctx, state.replay !== null ? state.replayWorld : state.world, w, h, now);
    if (night) lightsPass(list);
    Homes.overlay(ctx, state.places, now);  // who is inside each house, and their "z"s
    if (night) {
      ctx.save(); ctx.globalCompositeOperation = "lighter";
      state.lamps.forEach(([x, y]) => onScreen(x, y) && Life.glow(ctx, x + 0.2, y + 0.2, 25, 28));
      ctx.restore();
    }
    Object.values(state.places).forEach((p) => Buildings.label(ctx, p));
    for (const a of Object.values(state.agents)) {
      if (!a.anchor) continue;
      const you = a.body.slug === "player"; // your own villager always wears a "You" tag
      if (a.selected || a.hover || you) Life.nameTag(ctx, a.anchor, you ? "You" : a.body.name.split(" ")[0], a.colour);
      if (a.bubble && now < a.bubbleUntil) Life.bubble(ctx, a.anchor, a.bubble);
    }
    const o = state.overseer;
    if (o?.anchor && o.bubble && now < o.bubbleUntil) Life.bubble(ctx, o.anchor, o.bubble);
  }
}

// Plan 39: a picture of one place as it looks now, by day or night, with nobody but ``who`` there.
// It is drawn beside the map, whose camera is put back in the same moment.
function shoot(key, { night = false, who = [], w = 480, h = 270, zoom = 1.5 } = {}) {
  const p = state.places[key];
  if (!p || !state.world) return null;
  const was = { ctx, view: state.view, replay: state.replay, replayWorld: state.replayWorld, agents: state.agents, selected: state.selected };
  const cam = { x: Cam.x, y: Cam.y, zoom: Cam.zoom, follow: Cam.follow }, shot = document.createElement("canvas");
  shot.width = w; shot.height = h;
  try {
    ctx = shot.getContext("2d");
    state.view = { w, h, dpr: 1 };
    state.replay = state.world.round;
    state.replayWorld = { ...state.world, night, weather: "clear" };
    const there = who.filter((s) => was.agents[s]?.body);
    state.agents = Object.fromEntries(there.map((s, i) => {
      const [x, y] = slot(key, i, there.length), a = was.agents[s];
      return [s, { colour: a.colour, hair: a.hair, body: { ...a.body, place: key, status: "awake" }, gx: x, gy: y, tx: x, ty: y }];
    }));
    Cam.zoom = zoom; Cam.follow = null; Cam.version++;
    Iso.lookAt(p.x + p.w / 2, p.y + p.h / 2, w, h + 60);
    paint(performance.now(), true);
    return shot.toDataURL("image/jpeg", 0.82);
  } finally {
    ctx = was.ctx;
    Object.assign(state, { view: was.view, replay: was.replay, replayWorld: was.replayWorld, agents: was.agents, selected: was.selected });
    Object.assign(Cam, cam); Cam.version++;
  }
}

// What the other scripts may ask of the map (away.js, clip.js, the Chronicle).
window.Viewer = {
  state, shoot,
  async replay(round) {
    if (!replaying()) return enterReplay(round);
    $("replay-round").value = String(round);
    await showReplay(round);
  },
  replaying, leaveReplay,
  look(key) { const p = state.places[key]; if (p) Iso.lookAt(p.x + p.w / 2, p.y + p.h / 2, state.view.w, state.view.h); },
  // Where a villager is now, else their home (a card whose event has no place, away.js).
  whereIs(slug) {
    const b = state.agents[slug]?.body, home = b && (b.home ? `home_${b.home}` : "port");
    return [b?.place, home].find((k) => k && state.places[k]) || null;
  },
};

function pick(sx, sy) {
  let best = null, dist = 16 * Cam.zoom;
  for (const [slug, a] of Object.entries(state.agents)) {
    if (!a.anchor) continue;
    const d = Math.hypot(a.anchor[0] - sx, a.anchor[1] + 12 * Cam.zoom - sy);
    if (d < dist) { best = slug; dist = d; }
  }
  return best;
}

function placeAt(sx, sy) {
  const named = Object.values(state.places).find((p) => p.labelBox && sx >= p.labelBox[0] && sx <= p.labelBox[0] + p.labelBox[2] && sy >= p.labelBox[1] && sy <= p.labelBox[1] + p.labelBox[3]);
  if (named) return named; // a click on a building's name
  const [gx, gy] = Iso.unproject(sx, sy);
  return Object.values(state.places).find((p) => gx >= p.x && gx < p.x + p.w && gy >= p.y && gy < p.y + p.h + 1);
}

// Replay ends cleanly (the user's report of 2026-12-23): the button reads "back to live", the bar's
// newest hour, resume and Esc all end it. An hour still loading when replay ends, or when a
// newer hour is asked for, is dropped, so it cannot bring replay back.
let replayAsk = 0;

async function showReplay(round) {
  if (round >= state.world.round) return leaveReplay();  // the newest hour is the live map
  const ask = ++replayAsk, r = await api(`/api/world/replay?round=${round}`);
  if (ask !== replayAsk || !document.body.classList.contains("replaying")) return;
  state.replay = round;
  state.replayWorld = { time: r.time, night: r.night, weather: r.weather, round: r.round, hour: (6 + r.round) % 24 };
  for (const body of r.agents) { const a = state.agents[body.slug]; if (a) a.body = { ...a.body, place: body.place, status: body.status }; }
  placeAgents(true);
  renderClock();
  $("feed").innerHTML = "";
  r.events.forEach((e) => e.text && $("feed").insertAdjacentHTML("beforeend", `<li class="k-${e.kind}"><span class="t">${timeOf(e.round)}</span>${esc(e.text)}</li>`));
  showTab("feed");
}

function replaying() { return document.body.classList.contains("replaying"); }

async function enterReplay(round = state.world.round - 1) {
  const slider = $("replay-round"), button = $("replay");
  slider.max = String(state.world.round);
  slider.value = String(Math.max(0, Math.min(round, state.world.round - 1)));
  slider.classList.remove("hidden");
  document.body.classList.add("replaying");
  button.textContent = "back to live"; button.title = "Leave the replay and see the island now (Esc)";
  try { await showReplay(Number(slider.value)); } catch { await leaveReplay(); }
}

async function leaveReplay() {
  replayAsk++;  // an hour still loading is dropped
  const button = $("replay");
  state.replay = null;
  state.replayWorld = null;
  $("replay-round").classList.add("hidden");
  document.body.classList.remove("replaying");
  button.textContent = "replay"; button.title = "Look back at any past hour, rebuilt from the event log";
  Panels.refilter(state);
  renderClock();
  await refresh(true);
}

async function toggleReplay() { return replaying() ? leaveReplay() : enterReplay(); }

function showTab(name) {
  for (const t of ["live", "feed", "me"]) {
    $(t).classList.toggle("hidden", name !== t);
    $(`tab-${t}`).classList.toggle("on", name === t);
  }
  if (name === "me") Player.render(state);
}

function bindCamera() {
  let drag = null;
  canvas.onmousedown = (e) => { drag = { x: e.clientX, y: e.clientY, moved: false }; };
  window.onmouseup = (e) => {
    if (!drag) return;
    canvas.classList.remove("dragging");
    if (!drag.moved && Placer.active()) {  // doc 35: a left click places it (a right click cancels)
      if (e.button === 0) Placer.click(reloadMap);
      drag = null;
      return;
    }
    if (!drag.moved) {
      const r = canvas.getBoundingClientRect(), sx = e.clientX - r.left, sy = e.clientY - r.top;
      const slug = pick(sx, sy);
      const place = slug ? null : placeAt(sx, sy);
      if (slug) Panels.openCard(state, slug);
      else if (place) PlaceCard.open(state, place.key);
    }
    drag = null;
  };
  canvas.onmousemove = (e) => {
    const r = canvas.getBoundingClientRect(), sx = e.clientX - r.left, sy = e.clientY - r.top;
    if (drag) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) { drag.moved = true; canvas.classList.add("dragging"); }
      if (drag.moved) {
        Iso.pan(dx, dy); drag.x = e.clientX; drag.y = e.clientY;
        $("follow").classList.remove("on"); $("follow").textContent = "follow";
      }
      return;
    }
    if (Placer.active()) { const [gx, gy] = Iso.unproject(sx, sy); Placer.move(gx, gy, state.places); return; }  // doc 35
    const slug = pick(sx, sy);
    Object.entries(state.agents).forEach(([s, a]) => (a.hover = s === slug));
    const home = slug ? null : Homes.at(sx, sy, state.places);
    Homes.hover(home, sx, sy);  // a house shows its card (homes.js)
    const p = slug || home ? null : placeAt(sx, sy), tip = $("tip");
    if (p) { tip.textContent = `${p.name}${p.open ? "" : " (closed)"}`; tip.style.left = `${sx + 14}px`; tip.style.top = `${sy + 10}px`; tip.classList.remove("hidden"); }
    else tip.classList.add("hidden");
  };
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const r = canvas.getBoundingClientRect();
    const dy = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY; // lines to pixels
    Iso.zoomAt(Math.exp(-Math.max(-300, Math.min(300, dy)) * 0.0012), e.clientX - r.left, e.clientY - r.top);
  }, { passive: false });
  const act = {
    q: () => Iso.rotate(-1, state.view.w, state.view.h), e: () => Iso.rotate(1, state.view.w, state.view.h),
    "+": () => Iso.zoomAt(1.2, state.view.w / 2, state.view.h / 2), "=": () => Iso.zoomAt(1.2, state.view.w / 2, state.view.h / 2),
    "-": () => Iso.zoomAt(1 / 1.2, state.view.w / 2, state.view.h / 2), r: () => { Cam.follow = null; Iso.fit(state.view.w, state.view.h); },
    f: () => {
      Cam.follow = Cam.follow ? null : state.selected || "auto";
      if (Cam.follow === "auto") Cam.followSlug = Object.keys(state.agents).find((s) => state.agents[s].acting) || Cam.followSlug;
      $("follow").classList.toggle("on", !!Cam.follow);
      $("follow").textContent = Cam.follow === "auto" ? "following the action" : Cam.follow ? `following ${state.agents[Cam.follow]?.body?.name.split(" ")[0]}` : "follow";
    },
    w: () => Iso.pan(0, 60), s: () => Iso.pan(0, -60), a: () => Iso.pan(60, 0), d: () => Iso.pan(-60, 0),
    arrowup: () => Iso.pan(0, 60), arrowdown: () => Iso.pan(0, -60), arrowleft: () => Iso.pan(60, 0), arrowright: () => Iso.pan(-60, 0),
  };
  canvas.addEventListener("contextmenu", (e) => { if (Placer.active()) { e.preventDefault(); Placer.cancel(); } });
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && Placer.active()) { Placer.cancel(); return; }  // doc 35
    if (["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName)) return;
    const fn = act[e.key.toLowerCase()];
    if (fn) { e.preventDefault(); fn(); }
  });
  $("rot-l").onclick = act.q; $("rot-r").onclick = act.e; $("zoom-in").onclick = act["+"];
  $("zoom-out").onclick = act["-"]; $("home").onclick = act.r; $("follow").onclick = act.f;
}

async function start() {
  resize();
  const probe = await fetch("/api/world?include_map=false");
  if (probe.status === 409) {  // no simulation open (plan 16)
    if (!READ_ONLY) { location.href = "../menu/menu.html"; return; }
    document.getElementById("status").textContent = "No simulation is running right now.";
    return;
  }
  const [world, agents, events] = await Promise.all([api("/api/world"), api("/api/agents"), api("/api/world/events?limit=150")]);
  for (const a of agents) state.agents[a.slug] = { colour: a.colour, hair: hair(a.colour), body: a.body, known: true };
  agents.forEach((a) => $("feed-filter").insertAdjacentHTML("beforeend", `<option value="${a.slug}">${esc(a.name)}</option>`));
  applyWorld(world, false);
  events.forEach((e) => Panels.addFeed(state, e));
  setOverseer((await api("/api/overseer/where")).place);
  Pantheon.subscribe(onMessage);  // live events (transport.js)
  window.Ending?.check();
  window.Away?.greet(state);
  requestAnimationFrame(frame);
}

window.addEventListener("resize", resize);
{
  const foot = $("foot"), fold = $("fold");
  const set = (folded) => {
    foot.classList.toggle("folded", folded);
    fold.innerHTML = folded ? "&#9650; villagers" : "&#9660; villagers";
    try { localStorage.setItem("pantheon.foldBadges", folded ? "1" : ""); } catch { /* private mode */ }
  };
  set(globalThis.localStorage?.getItem("pantheon.foldBadges") === "1");
  fold.onclick = () => set(!foot.classList.contains("folded"));
}
if (window.ResizeObserver) new ResizeObserver(resize).observe(canvas.parentElement); // the badge bar can grow a row
bindCamera();
if (READ_ONLY) {
  const play = $("play"); if (play) play.disabled = true;
  const speed = $("speed"); if (speed) speed.disabled = true;
}
$("tab-live").onclick = () => showTab("live");
$("tab-feed").onclick = () => showTab("feed");
$("tab-me").onclick = () => showTab("me");
$("replay").onclick = toggleReplay;
$("replay-round").oninput = (e) => showReplay(Number(e.target.value));
$("play").onclick = () => {
  if (READ_ONLY) return;
  const resume = !!state.world.paused;
  if (resume && replaying()) leaveReplay();  // resuming plays the live island
  Busy.press($("play"), resume, () => post(`/api/overseer/${resume ? "resume" : "pause"}`).then(() => refresh(false)));
};
$("speed").onchange = (e) => { if (READ_ONLY) return; post("/api/overseer/speed", { seconds_per_round: Number(e.target.value) }); };
$("feed-filter").onchange = () => { Panels.refilter(state); showTab("feed"); };
$("badges").onclick = (e) => {
  const b = e.target.closest(".badge");
  if (!b) return;
  Panels.openCard(state, b.dataset.slug);
  const a = state.agents[b.dataset.slug];
  if (a) Iso.lookAt(a.gx, a.gy, state.view.w, state.view.h);
};
start();
})();
