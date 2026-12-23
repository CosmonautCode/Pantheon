// The open places in the game (the user's designs of 2026-12-19). Each prop of a place's model
// is drawn once into an image for its camera turn and zoom step, like the buildings (models.js),
// and copied each frame at its own depth, so villagers pass in front of it and behind it. The
// flat ground (paving, crops, lawn) is laid into the terrain image instead (ground.js).
(() => {
"use strict";
const MAX_ZOOM = 3, SETTLE_MS = 150, PER_FRAME = 6, MAX_IMAGES = 700, PAD = 0.8;
const built = new Map();  // place key -> { sig, items }
const cache = new Map();  // image key -> image; the oldest go first
const pace = { zoom: null, changed: 0, now: 0, left: 0, drawn: 0 };

const has = (p) => !!(window.OutdoorModels && OutdoorModels[p.kind]);
// The things in a place that come and go: the stalls and benches that stand, and the graves.
function look(p, graves) {
  const stands = [];
  for (let i = 0; i < 10; i++) stands.push(OpenWear.stands(p, i) ? 1 : 0);
  return { stands, graves };
}
function make(p, lk) {
  const m = OutdoorModels[p.kind];
  if (p.kind === "graveyard") return m(p, lk.graves);
  if (p.kind === "market" || p.kind === "park") return m(p, (i) => !!lk.stands[i]);
  return m(p);
}
// The model's props for this place, its look and the camera turn: made again only on a change.
function items(p, graves = 0) {
  const lk = look(p, graves), sig = [p.x, p.y, p.w, p.h, p.door, Iso.Cam.rot, lk.stands.join(""), lk.graves].join("|");
  const had = built.get(p.key);
  if (had && had.sig === sig) return had.items;
  const list = make(p, lk).items.map((it, i) => Object.assign(it, { id: `${p.key}|${sig}|${i}` }));
  built.set(p.key, { sig, items: list });
  return list;
}

function frame(still = false) {
  pace.now = performance.now(); pace.left = PER_FRAME;
  if (still) { pace.zoom = Iso.Cam.zoom; pace.changed = 0; pace.left = Infinity; return; }  // a picture: every image sharp at once
  if (Iso.Cam.zoom !== pace.zoom) { pace.zoom = Iso.Cam.zoom; pace.changed = pace.now; }
}
// The image of one prop at this zoom (up to MAX_ZOOM). While the zoom moves, or this frame's few
// new images are spent, the last image of the prop is scaled; a prop never drawn is drawn.
function image(it, pass) {
  const real = Iso.Cam.zoom, dpr = window.devicePixelRatio || 1, level = Math.min(real, MAX_ZOOM).toFixed(3);
  const key = `${it.id}|${pass}|${dpr}|${level}`;
  let m = cache.get(key);
  if (m) return m;
  const near = it.near?.[pass];
  if (near && (pace.now - pace.changed < SETTLE_MS || pace.left <= 0)) return near;
  Iso.Cam.zoom = Number(level);
  try { m = draw(it, pass, dpr, level); } finally { Iso.Cam.zoom = real; }
  while (cache.size >= MAX_IMAGES) cache.delete(cache.keys().next().value);
  cache.set(key, m);
  (it.near ||= {})[pass] = m;
  return m;
}
function draw(it, pass, dpr, level) {
  pace.drawn += 1; pace.left -= 1;
  const z = Iso.Cam.zoom, [x0, y0, x1, y1] = it[2], top = (it.top || 30) + 12, pts = [];
  for (const [x, y] of [[x0 - PAD, y0 - PAD], [x1 + PAD, y0 - PAD], [x1 + PAD, y1 + PAD], [x0 - PAD, y1 + PAD]]) for (const h of [0, top]) pts.push(Iso.screen(x, y, h));
  const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]);
  const left = Math.floor(Math.min(...xs)), up = Math.floor(Math.min(...ys));
  const w = Math.ceil(Math.max(...xs) - left), h = Math.ceil(Math.max(...ys) - up);
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.ceil(w * dpr)); canvas.height = Math.max(1, Math.ceil(h * dpr));
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, -left * dpr, -up * dpr);
  if (pass === "lights") g.globalCompositeOperation = "destination-out";
  const keep = { ...Eng.state };
  Object.assign(Eng.state, { pass, place: null });
  try { it[1](g); } finally { Object.assign(Eng.state, keep); }
  const [ax, ay] = Iso.screen(x0, y0, 0);
  return { canvas, dx: left - ax, dy: up - ay, w, h, z, level };
}
// At the image's own zoom it lands on whole pixels, so the copy is not resampled.
function blit(ctx, it, pass) {
  const m = image(it, pass), [ax, ay] = Iso.screen(it[2][0], it[2][1], 0), k = Iso.Cam.zoom / m.z;
  if (Math.abs(k - 1) > 1e-6) { ctx.drawImage(m.canvas, ax + m.dx * k, ay + m.dy * k, m.w * k, m.h * k); return; }
  const d = window.devicePixelRatio || 1;
  ctx.drawImage(m.canvas, Math.round((ax + m.dx) * d) / d, Math.round((ay + m.dy) * d) / d, m.canvas.width / d, m.canvas.height / d);
}
// Draw one prop: by day its image; in the lights pass it hides what is behind it, and a lamp
// lays its light.
function prop(ctx, it) {
  blit(ctx, it, "scene");
  if (Eng.state.pass === "lights" && it.lit) { ctx.save(); ctx.globalCompositeOperation = "source-over"; blit(ctx, it, "lights"); ctx.restore(); }
}
// The flat ground of an open place, painted into the terrain image (ground.js).
function ground(ctx, p) {
  if (!has(p)) return;
  const m = make(p, { stands: [], graves: 0 });
  if (m.ground) m.ground(ctx);
}

window.Outdoor = { has, items, prop, ground, frame, pace, clear: () => { cache.clear(); built.clear(); } };
})();
